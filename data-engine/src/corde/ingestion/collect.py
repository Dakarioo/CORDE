"""Collecte : cache Bronze, pagination, contrôle du schéma, journal.

La reprise après interruption n'a pas de mécanisme propre : chaque page est enregistrée dès sa réception,
donc relancer la même commande ne redemande que ce qui manque.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from corde.config import Settings
from corde.connectors.base import ApiRequest, Connector
from corde.connectors.http import HttpClient, SourceError
from corde.connectors.jolpica import JolpicaConnector
from corde.connectors.openf1 import OpenF1Connector
from corde.ingestion.journal import CACHED, FAILED, LOADED, UNCHANGED, Journal, Load
from corde.models.raw import SchemaChanged, contract_version, inspect_schema
from corde.storage.bronze import BronzeRecord, BronzeStore


class IncompletePages(Exception):
    """Les pages réunies ne donnent pas le total annoncé : la ressource a changé pendant la lecture."""


class MissingOffline(Exception):
    """Le mode hors ligne demande une réponse absente de Bronze."""


@dataclass(frozen=True)
class Collected:
    """Données aplaties d'une ressource et leur provenance."""

    provider: str
    resource: str
    records: list[dict[str, Any]]
    collected_at: datetime  # dernière fois que le contenu a changé
    checked_at: datetime  # dernière fois que le fournisseur a été interrogé


def _count(pages: list[BronzeRecord]) -> int:
    return sum(page.meta["record_count"] for page in pages)


class Collector:
    def __init__(
        self,
        connectors: dict[str, Connector],
        bronze: BronzeStore,
        journal: Journal,
        licences: dict[str, str],
        *,
        offline: bool = False,
        as_of: datetime | None = None,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._connectors = connectors
        self._bronze = bronze
        self._journal = journal
        self._licences = licences
        self._offline = offline or as_of is not None
        self._as_of = as_of
        self.now = now

    @property
    def is_replay(self) -> bool:
        return self._as_of is not None

    def verify_bronze(self) -> list[str]:
        """Réponses dont le contenu ne correspond plus à l'empreinte prise à la collecte."""
        return self._bronze.damaged()

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        journal: Journal,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        **options: Any,
    ) -> Collector:
        http = settings.pipeline["http"]
        clients = {
            name: HttpClient(
                base_url=source.base_url,
                rate_limits=source.rate_limits,
                timeout_s=source.timeout_s,
                transport=transport,
                sleep=sleep,
                sent_ago=journal.sent_ago(name, max(period for _, period in source.rate_limits)),
                **http,
            )
            for name, source in settings.sources.items()
        }
        connectors: dict[str, Connector] = {
            "jolpica": JolpicaConnector(clients["jolpica"]),
            "openf1": OpenF1Connector(clients["openf1"]),
        }
        licences = {name: source.licence for name, source in settings.sources.items()}
        return cls(connectors, BronzeStore(settings.bronze_dir), journal, licences, **options)

    def collect(
        self, provider: str, resource: str, *, ttl: timedelta | None, force: bool = False, **scope: Any
    ) -> Collected:
        """`ttl=None` : contenu définitif, jamais redemandé tant que Bronze l'a (sauf `force`)."""
        request = self._connectors[provider].request(resource, **scope)
        details = {
            "layer": "bronze", "source": provider, "entity": resource, "scope": request.slug,
            "started_at": datetime.now(UTC), "source_version": contract_version(provider, resource),
        }  # fmt: skip
        pages: list[BronzeRecord] = []
        try:
            collected = self._collect(request, ttl, force, pages)
        except Exception as error:
            message = f"{type(error).__name__}: {error}"
            self._journal.load(Load(**details, status=FAILED, records_read=_count(pages), error_message=message))
            raise
        new = [page for page in pages if page.is_new_version]
        status = LOADED if new else CACHED if all(page.is_cached for page in pages) else UNCHANGED
        checksum = hashlib.sha256("".join(page.meta["sha256"] for page in pages).encode()).hexdigest()
        self._journal.load(
            Load(
                **details,
                status=status,
                records_read=len(collected.records),
                records_written=_count(new),
                checksum=checksum,
            )
        )
        return collected

    def _collect(
        self, request: ApiRequest | None, ttl: timedelta | None, force: bool, pages: list[BronzeRecord]
    ) -> Collected:
        provider, resource = request.provider, request.resource
        connector = self._connectors[provider]
        records: list[dict[str, Any]] = []
        announced: int | None = None
        while request:
            page = self._page(connector, request, ttl, force)
            payload = page.payload()
            pages.append(page)
            records += connector.records(resource, payload)
            announced = connector.announced_total(payload)
            request = connector.next_page(request, payload)
        if announced is not None and announced != len(records):
            raise IncompletePages(f"{provider}/{resource} : {len(records)} reçus pour {announced} annoncés")
        report = inspect_schema(provider, resource, records)
        if report.broken:
            self._journal.write("schema_broken", provider=provider, resource=resource, notes=report.notes)
            raise SchemaChanged(f"{provider}/{resource} : {'; '.join(report.notes)}")
        return Collected(
            provider,
            resource,
            records,
            collected_at=max(page.collected_at for page in pages),
            checked_at=min(page.checked_at for page in pages),
        )

    def _page(self, connector: Connector, request: ApiRequest, ttl: timedelta | None, force: bool) -> BronzeRecord:
        cached = self._bronze.latest(request, self._as_of)
        described = {"provider": request.provider, "resource": request.resource, "request": request.slug}
        fresh = cached and (ttl is None or self.now() - cached.checked_at < ttl)
        if cached and (self._offline or (fresh and not force)):
            self._journal.write("cache_hit", **described)
            return replace(cached, is_cached=True)
        if self._offline:
            raise MissingOffline(f"Absent de Bronze : {request.provider}{request.path} {dict(request.params)}")
        try:
            result = connector.send(request)
        except SourceError as error:
            self._journal.write("failed", **described, status=error.status, error=str(error), retryable=error.retryable)
            raise
        records = connector.records(request.resource, json.loads(result.body))
        notes = inspect_schema(request.provider, request.resource, records).notes
        record = self._bronze.put(
            request,
            result,
            now=self.now(),
            record_count=len(records),
            licence=self._licences[request.provider],
            contract_version=contract_version(request.provider, request.resource),
            schema_notes=notes,
        )
        self._journal.write(
            "fetched_new" if record.is_new_version else "fetched_unchanged",
            **described,
            status=result.status,
            attempts=result.attempts,
            elapsed_ms=result.elapsed_ms,
            retried_for=list(result.problems),
            bytes=len(result.body),
            records=len(records),
            schema_notes=notes,
        )
        return record
