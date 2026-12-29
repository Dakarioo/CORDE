"""Chaîne historique : une version de F1DB devient des tables Silver et Gold, sans aucun accès aux autres fournisseurs.

    data/f1db/bronze/f1db/<version>-<empreinte>/f1db-csv.tgz    archive officielle, jamais modifiée
                                                release.json    provenance : version, dates, empreintes, licence
    data/f1db/bronze/f1db/state.json                            version en service, dernier contrôle
    data/f1db/{silver,gold,quality,journal}/                    mêmes couches que le reste du moteur

Bronze garde chaque version chargée : n'importe laquelle peut redevenir la version en service, sans réseau.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from corde import __version__
from corde.analytics.gold import build_gold, connect
from corde.config import Settings
from corde.connectors.f1db import PROVIDER, F1dbConnector, LicenceText, Release, ReleaseRejected
from corde.connectors.http import HttpClient
from corde.ingestion.journal import Journal, record_silver
from corde.models.f1db import ARCHIVE, CONTRACT_VERSION, read_archive
from corde.quality.checks import QualityReport, run_season_checks
from corde.storage.files import read_json, write_atomic, write_json
from corde.storage.lake import Lake
from corde.transformations.f1db import F1dbIdentity, build_season, known_seasons
from corde.transformations.silver import frame


class NotCollected(Exception):
    """Aucune version de F1DB n'est encore en Bronze."""


@dataclass(frozen=True)
class StoredRelease:
    folder: Path
    meta: dict[str, Any]
    checked_at: datetime

    @property
    def tag(self) -> str:
        return self.meta["tag"]

    @property
    def version(self) -> str:
        return self.meta["version"]

    @property
    def collected_at(self) -> datetime:
        return datetime.fromisoformat(self.meta["collected_at"])

    def archive(self) -> bytes:
        body = (self.folder / ARCHIVE).read_bytes()
        if hashlib.sha256(body).hexdigest() != self.meta["sha256"]:
            raise ValueError(f"Bronze altéré : {self.folder / ARCHIVE} ne correspond plus à son empreinte")
        return body


class ReleaseBronze:
    """Archives de F1DB. Un dossier par contenu : republier la même version sous le même nom en crée un autre."""

    def __init__(self, root: Path) -> None:
        self.root = root / PROVIDER

    @property
    def _state(self) -> Path:
        return self.root / "state.json"

    def current(self) -> StoredRelease | None:
        if not self._state.exists():
            return None
        state = read_json(self._state)
        return self._open(self.root / state["current"], datetime.fromisoformat(state["checked_at"]))

    def find(self, tag: str) -> StoredRelease | None:
        """Copie la plus récente d'une version."""
        copies = [self._open(path.parent) for path in self.root.glob(f"{tag}-*/release.json")]
        return max((copy for copy in copies if copy.tag == tag), key=lambda copy: copy.collected_at, default=None)

    def put(self, release: Release, licence: LicenceText, body: bytes, now: datetime) -> StoredRelease:
        digest = hashlib.sha256(body).hexdigest()
        folder = self.root / f"{release.tag}-{digest[:12]}"
        write_atomic(folder / ARCHIVE, body)
        # La fiche s'écrit en dernier : sans elle, le dossier n'est pas une version chargée.
        write_json(
            folder / "release.json",
            {
                "provider": PROVIDER,
                "tag": release.tag,
                "version": release.version,
                "url": release.url,
                "published_at": release.published_at.isoformat(),
                "collected_at": now.isoformat(),
                "asset": ARCHIVE,
                "asset_id": release.assets[ARCHIVE],
                "bytes": len(body),
                "sha256": digest,
                "licence_text": licence.blob,
                "licence_url": licence.url,
                "contract_version": CONTRACT_VERSION,
                "engine_version": __version__,
            },
        )
        return self._open(folder)

    def use(self, stored: StoredRelease, now: datetime) -> StoredRelease:
        write_json(self._state, {"current": stored.folder.name, "checked_at": now.isoformat()})
        return StoredRelease(stored.folder, stored.meta, now)

    @staticmethod
    def _open(folder: Path, checked_at: datetime | None = None) -> StoredRelease:
        meta = read_json(folder / "release.json")
        return StoredRelease(folder, meta, checked_at or datetime.fromisoformat(meta["collected_at"]))


class F1dbEngine:
    """Seul point d'entrée de la chaîne. Il ne construit aucun client Jolpica ni OpenF1."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.settings = settings.f1db
        self.journal = Journal(self.settings.journal_dir)
        self.bronze = ReleaseBronze(self.settings.bronze_dir)
        self.lake = Lake(self.settings.silver_dir)
        self._transport, self._sleep, self._now = transport, sleep, now

    def _connector(self) -> F1dbConnector:
        source = self.settings.sources[PROVIDER]
        return F1dbConnector(
            HttpClient(
                base_url=source.base_url,
                rate_limits=source.rate_limits,
                timeout_s=source.timeout_s,
                transport=self._transport,
                sleep=self._sleep,
                # Dans GitHub Actions, les machines partagent leur adresse : sans jeton, le quota est vite épuisé.
                token=os.environ.get("GITHUB_TOKEN"),
                **self.settings.pipeline["http"],
            )
        )

    def latest(self) -> Release:
        """Version à charger : celle que fige la configuration, sinon la dernière version stable."""
        return self._connector().release(self.settings.f1db_pinned)

    def collect(self, tag: str | None = None, *, offline: bool = False) -> StoredRelease:
        """Met une version en service. L'archive n'est téléchargée que si Bronze ne l'a pas déjà."""
        now = self._now().astimezone(UTC)
        if offline:
            stored = self.bronze.find(tag) if tag else self.bronze.current()
            if stored is None:
                raise NotCollected(f"F1DB {tag or ''} : aucune archive en Bronze, collecte à faire en ligne")
            return self.bronze.use(stored, now) if tag else stored
        connector = self._connector()
        release = connector.release(tag or self.settings.f1db_pinned)
        stored = self.bronze.find(release.tag)
        if stored and stored.meta["asset_id"] == release.assets[ARCHIVE]:
            self.journal.write("cache_hit", provider=PROVIDER, resource=release.tag)
            return self.bronze.use(stored, now)
        body = connector.archive(release)
        version, _ = read_archive(body)  # une archive inutilisable n'entre pas en Bronze
        if version != release.version:
            raise ReleaseRejected(f"F1DB {release.tag} : l'archive se présente comme la version {version}")
        stored = self.bronze.put(release, connector.licence(release.tag), body, now)
        self.journal.write(
            "fetched_new", provider=PROVIDER, resource=release.tag, bytes=len(body), sha256=stored.meta["sha256"]
        )
        return self.bronze.use(stored, now)

    def build(self) -> list[int]:
        """Silver puis Gold, d'après la version en service. Renvoie les saisons construites."""
        stored = self.bronze.current()
        if stored is None:
            raise NotCollected("F1DB : aucune version en Bronze. Commencer par : corde f1db")
        _, tables = read_archive(stored.archive())
        seasons = known_seasons(tables, self.settings.pipeline["f1db"]["first_season"])
        identity = F1dbIdentity(self.settings.f1db_identity)
        # Tout est calculé avant la première écriture : une saison refusée ne laisse pas Silver à moitié remplacé.
        built = {}
        for season in seasons:
            started, frames = datetime.now(UTC), build_season(season, tables, identity)
            frames["season_provenance"] = frame(
                "season_provenance",
                [
                    {
                        "season": season,
                        "provider": PROVIDER,
                        "resource": ARCHIVE,
                        "record_count": sum(table.height for table in frames.values()),
                        "collected_at": stored.collected_at,
                        "checked_at": stored.checked_at,
                        "version": stored.version,
                        "url": stored.meta["url"],
                    }
                ],
            )
            built[season] = (started, frames)
        self._forget(set(seasons))
        for season, (started, frames) in built.items():
            for table, content in frames.items():
                change = self.lake.write(table, content, season=season)
                record_silver(self.journal, change, table, str(season), started, source=stored.tag)
        build_gold(self.settings)
        self.journal.write("f1db_built", version=stored.version, seasons=seasons)
        return seasons

    def _forget(self, seasons: set[int]) -> None:
        """Retire les saisons que cette version ne contient pas : revenir en arrière ne doit rien laisser de l'autre."""
        for path in self.lake.root.glob("*/season=*"):
            if int(path.name.removeprefix("season=")) not in seasons:
                shutil.rmtree(path)

    def check(self) -> list[QualityReport]:
        with connect(self.settings.gold_path, read_only=True) as gold:
            seasons = [season for (season,) in gold.execute("SELECT season FROM dim_season ORDER BY 1").fetchall()]
            reports = [run_season_checks(gold, season) for season in seasons]
        for report in reports:
            write_json(self.settings.quality_dir / f"{report.subject}.json", report.as_dict())
            self.journal.write("quality", subject=report.subject, **report.counts())
        return reports
