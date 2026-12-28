"""Couche Bronze : réponses brutes, compressées, datées et jamais modifiées.

    bronze/<fournisseur>/<ressource>/<requête>/<instant>_<empreinte>.json.gz        corps exact reçu
                                               <instant>_<empreinte>.meta.json      provenance
                                               state.json                           version courante, dernier contrôle

Une réponse identique à la précédente ne crée aucun fichier : seule la date de contrôle avance.
Une réponse différente crée une nouvelle version et conserve l'ancienne.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from corde import __version__
from corde.connectors.base import ApiRequest
from corde.connectors.http import HttpResult
from corde.storage.files import read_json, write_atomic, write_json


@dataclass(frozen=True)
class BronzeRecord:
    body_path: Path
    meta: dict[str, Any]
    checked_at: datetime
    is_new_version: bool = False
    is_cached: bool = False  # relu sans interroger le fournisseur

    @property
    def collected_at(self) -> datetime:
        """Instant où ce contenu a été vu pour la première fois."""
        return datetime.fromisoformat(self.meta["collected_at"])

    def payload(self) -> Any:
        body = gzip.decompress(self.body_path.read_bytes())
        if hashlib.sha256(body).hexdigest() != self.meta["sha256"]:
            raise ValueError(f"Bronze altéré : {self.body_path} ne correspond plus à son empreinte")
        return json.loads(body)


class BronzeStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def damaged(self) -> list[str]:
        """Relit chaque version conservée, y compris les anciennes, et compare son empreinte."""
        found = []
        for path in sorted(self.root.rglob("*.meta.json")):
            body = path.with_name(path.name.replace(".meta.json", ".json.gz"))
            try:
                BronzeRecord(body, read_json(path), datetime.now(UTC)).payload()
            except (OSError, EOFError, ValueError, zlib.error):
                found.append(body.relative_to(self.root).as_posix())
        return found

    def _folder(self, request: ApiRequest) -> Path:
        return self.root / request.provider / request.resource / request.slug

    def latest(self, request: ApiRequest, as_of: datetime | None = None) -> BronzeRecord | None:
        """Version courante, ou celle qui l'était à l'instant `as_of`."""
        folder = self._folder(request)
        state_path = folder / "state.json"
        if not state_path.exists():
            return None
        if as_of:
            return self._version_at(folder, as_of)
        state = read_json(state_path)
        return BronzeRecord(
            body_path=folder / f"{state['current']}.json.gz",
            meta=read_json(folder / f"{state['current']}.meta.json"),
            checked_at=datetime.fromisoformat(state["checked_at"]),
        )

    @staticmethod
    def _version_at(folder: Path, as_of: datetime) -> BronzeRecord | None:
        versions = [(read_json(path), path) for path in folder.glob("*.meta.json")]
        known = [
            (datetime.fromisoformat(meta["collected_at"]), path.name, meta, path)
            for meta, path in versions
            if datetime.fromisoformat(meta["collected_at"]) <= as_of
        ]
        if not known:
            return None
        collected_at, name, meta, path = max(known, key=lambda item: item[:2])
        return BronzeRecord(path.with_name(name.replace(".meta.json", ".json.gz")), meta, collected_at)

    def put(
        self,
        request: ApiRequest,
        result: HttpResult,
        *,
        now: datetime,
        record_count: int,
        licence: str,
        contract_version: str,
        schema_notes: list[str],
    ) -> BronzeRecord:
        json.loads(result.body)  # un corps illisible n'entre pas en Bronze comme une donnée valide
        folder = self._folder(request)
        digest = hashlib.sha256(result.body).hexdigest()
        previous = self.latest(request)
        checked_at = now.astimezone(UTC)
        if previous and previous.meta["sha256"] == digest:
            stem = previous.body_path.name.removesuffix(".json.gz")
            meta, is_new = previous.meta, False
        else:
            stem, is_new = f"{checked_at:%Y%m%dT%H%M%SZ}_{digest[:12]}", True
            meta = {
                "provider": request.provider,
                "resource": request.resource,
                "url": result.url,
                "params": dict(request.params),
                "collected_at": checked_at.isoformat(),
                "http_status": result.status,
                "content_type": result.headers.get("content-type"),
                "last_modified": result.headers.get("last-modified"),
                "bytes": len(result.body),
                "sha256": digest,
                "record_count": record_count,
                "licence": licence,
                "contract_version": contract_version,
                "schema_notes": schema_notes,
                "engine_version": __version__,
            }
            # mtime=0 : même contenu, mêmes octets, quel que soit le jour.
            write_atomic(folder / f"{stem}.json.gz", gzip.compress(result.body, compresslevel=9, mtime=0))
            write_json(folder / f"{stem}.meta.json", meta)
        # L'état s'écrit en dernier : une interruption avant cette ligne laisse la version précédente en place.
        write_json(folder / "state.json", {"current": stem, "checked_at": checked_at.isoformat()})
        return BronzeRecord(folder / f"{stem}.json.gz", meta, checked_at, is_new)
