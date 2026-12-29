"""Publication atomique et versionnée.

    publication/releases/<identifiant>/v1/...   arborescence complète, prête pour GitHub Pages
    publication/current.json                    pointeur vers la dernière publication valide

La nouvelle publication est préparée à part, contrôlée en entier, puis renommée ; le pointeur change en dernier.
Avant ce dernier geste, n'importe quel échec laisse la publication précédente intacte.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from corde import __version__
from corde.config import Settings, SourceConfig
from corde.models.publication import (
    FILE_KINDS,
    CircuitsIndex,
    FileEntry,
    Manifest,
    ManifestSource,
    Partition,
    PublishedFile,
    SeasonFile,
    SeasonsIndex,
    SourceRef,
)
from corde.storage.files import read_json, write_atomic, write_json

DISCLAIMER = (
    "Projet non officiel, sans lien avec les sociétés du groupe Formula 1. F1, FORMULA ONE et GRAND PRIX sont des "
    "marques de Formula One Licensing B.V. Données fournies sans garantie"
)
CATALOG = "seasons/index.json"  # sa présence annonce un catalogue complet : saisons, index, circuits
SEASON_FILES = ("season", "drivers", "constructors", "results")


class PublicationRejected(Exception):
    """La nouvelle publication est refusée ; la précédente reste en ligne."""


@dataclass(frozen=True)
class PublicationResult:
    manifest: Manifest
    folder: Path
    is_new: bool


class ReleaseStore:
    def __init__(self, settings: Settings, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self.root = settings.publication_dir
        self._limits = settings.pipeline["publication"]
        self._sources = settings.sources
        self._now = now

    @property
    def pointer(self) -> Path:
        return self.root / "current.json"

    def current_folder(self) -> Path | None:
        if not self.pointer.exists():
            return None
        return self.root / "releases" / read_json(self.pointer)["publication_id"]

    def current(self) -> Manifest | None:
        folder = self.current_folder()
        return Manifest.model_validate_json((folder / "v1" / "manifest.json").read_bytes()) if folder else None

    def publish(self, files: dict[str, PublishedFile], partitions: list[Partition]) -> PublicationResult:
        """Ajoute ou remplace des fichiers ; tout ce qui n'est pas fourni est repris de la publication en cours.

        Exception : un catalogue fourni remplace l'ancien en entier, pour ne jamais mêler deux générations d'index.
        """
        staging = self.root / f"staging-{os.getpid()}"
        shutil.rmtree(staging, ignore_errors=True)
        try:
            return self._publish(staging, files, partitions)
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    def _publish(
        self, staging: Path, files: dict[str, PublishedFile], partitions: list[Partition]
    ) -> PublicationResult:
        previous_folder, previous = self.current_folder(), self.current()
        target = staging / "v1"
        merged = self._carry_over(target, files, partitions)
        for path, content in files.items():
            write_atomic(target / path, content.model_dump_json().encode("utf-8"))
        entries, contents = self._inspect(target)
        seasons = self._check(entries, contents, merged)
        now = self._now().astimezone(UTC)
        fingerprint = hashlib.sha256("".join(f"{item.path}{item.sha256}" for item in entries).encode()).hexdigest()
        sources = _sources(self._sources, contents)
        manifest = Manifest(
            publication_id=f"{now:%Y%m%dT%H%M%SZ}-{fingerprint[:8]}",
            published_at=now,
            engine_version=__version__,
            previous_publication_id=previous.publication_id if previous else None,
            seasons=seasons,
            licence=sources[0].licence,
            licence_url=sources[0].licence_url,
            attribution=[source.attribution for source in sources],
            sources=sources,
            disclaimer=_disclaimer(sources),
            partitions=sorted(merged.values(), key=lambda item: item.event_id),
            files=entries,
        )
        if previous and previous_folder and _content(previous) == _content(manifest):
            return PublicationResult(previous, previous_folder, is_new=False)
        write_atomic(target / "manifest.json", manifest.model_dump_json().encode("utf-8"))
        folder = self.root / "releases" / manifest.publication_id
        folder.parent.mkdir(parents=True, exist_ok=True)
        os.replace(staging, folder)
        write_json(self.pointer, {"publication_id": manifest.publication_id, "published_at": now.isoformat()})
        self._prune()
        return PublicationResult(manifest, folder, is_new=True)

    def _carry_over(
        self, target: Path, files: dict[str, PublishedFile], partitions: list[Partition]
    ) -> dict[str, Partition]:
        """Reprend ce que cette publication ne remplace pas. Renvoie tous les Grands Prix à annoncer."""
        folder, previous = self.current_folder(), self.current()
        if folder is None or previous is None:
            return {item.event_id: item for item in partitions}
        shutil.copytree(folder / "v1", target, ignore=shutil.ignore_patterns("manifest.json"))
        for partition in partitions:  # un Grand Prix republié remplace tout son dossier
            shutil.rmtree(target / "seasons" / str(partition.season) / partition.event_id, ignore_errors=True)
        if CATALOG in files:
            for path in target.rglob("*.json"):
                if not _event_folder(path.relative_to(target).as_posix()):
                    path.unlink()
        return {item.event_id: item for item in [*previous.partitions, *partitions]}

    def _check(
        self, entries: list[FileEntry], contents: dict[str, PublishedFile], partitions: dict[str, Partition]
    ) -> list[int]:
        """Refuse un ensemble incohérent ou incomplet. Renvoie les saisons couvertes."""
        self._check_links(entries, partitions)
        return self._check_catalog(contents, partitions, self.current())

    def _inspect(self, target: Path) -> tuple[list[FileEntry], dict[str, PublishedFile]]:
        """Relit chaque fichier depuis le disque, y compris ceux repris, et vérifie son contrat et son poids."""
        entries, contents = [], {}
        for path in sorted(target.rglob("*.json")):
            relative = path.relative_to(target).as_posix()
            entry, contents[relative] = self._entry(relative, path.read_bytes())
            entries.append(entry)
        if not entries:
            raise PublicationRejected("Aucun fichier à publier")
        total_mb = sum(entry.bytes for entry in entries) / 1e6
        if total_mb > self._limits["max_total_mb"]:
            raise PublicationRejected(f"{total_mb:.0f} Mo au total, limite fixée à {self._limits['max_total_mb']} Mo")
        return entries, contents

    def _entry(self, path: str, body: bytes) -> tuple[FileEntry, PublishedFile]:
        try:
            kind = _kind(body)
            content = FILE_KINDS[kind].model_validate_json(body)
        except (ValidationError, KeyError, ValueError) as error:
            raise PublicationRejected(f"{path} ne respecte pas son contrat : {error}") from error
        packed = len(gzip.compress(body, mtime=0))
        if packed > self._limits["max_file_gzip_kb"] * 1000:
            limit = self._limits["max_file_gzip_kb"]
            raise PublicationRejected(f"{path} pèse {packed / 1000:.0f} ko compressé, limite fixée à {limit} ko")
        digest = hashlib.sha256(body).hexdigest()
        entry = FileEntry(
            path=path,
            kind=kind,
            sha256=digest,
            version=digest[:8],
            bytes=len(body),
            gzip_bytes=packed,
            data_updated_at=content.data_updated_at,
        )
        return entry, content

    @staticmethod
    def _check_links(entries: list[FileEntry], partitions: dict[str, Partition]) -> None:
        """Le site suit le manifeste : tout Grand Prix annoncé doit avoir ses fichiers, et réciproquement."""
        paths = {entry.path for entry in entries}
        announced = set()
        for item in partitions.values():
            folder = f"seasons/{item.season}/{item.event_id}"
            announced.add(folder)
            expected = {f"seasons/{item.season}/season.json", f"{folder}/event.json"}
            expected |= {f"{folder}/{code}/{name}.json" for code in item.sessions for name in ("results", "laps")}
            if missing := expected - paths:
                raise PublicationRejected(f"Fichiers annoncés mais absents : {sorted(missing)}")
        orphans = {path for path in paths if (folder := _event_folder(path)) and folder not in announced}
        if orphans:
            raise PublicationRejected(f"Fichiers sans Grand Prix déclaré : {sorted(orphans)}")

    @staticmethod
    def _check_catalog(
        contents: dict[str, PublishedFile], partitions: dict[str, Partition], previous: Manifest | None
    ) -> list[int]:
        """Les index, les saisons et les Grands Prix doivent raconter la même chose. Renvoie les saisons couvertes."""
        index = contents.get(CATALOG)
        if not isinstance(index, SeasonsIndex):
            return []  # publication antérieure au contrat 1.1.0
        seasons = [entry.season for entry in index.seasons]
        if lost := set(previous.seasons if previous else []) - set(seasons):
            raise PublicationRejected(f"Saisons présentes dans la publication en cours mais absentes : {sorted(lost)}")
        circuits = contents.get("circuits/index.json")
        expected = {"metrics.json", "drivers/index.json", "constructors/index.json", "circuits/index.json"}
        expected |= {f"seasons/{season}/{name}.json" for season in seasons for name in SEASON_FILES}
        if isinstance(circuits, CircuitsIndex):
            expected |= {f"circuits/{circuit.circuit_id}.json" for circuit in circuits.circuits}
        if missing := expected - contents.keys():
            raise PublicationRejected(f"Fichiers annoncés mais absents : {sorted(missing)}")
        listed = {
            event.event_id: event.sessions
            for file in contents.values()
            if isinstance(file, SeasonFile)
            for event in file.events
            if event.sessions
        }
        if listed != {name: list(item.sessions) for name, item in partitions.items()}:
            raise PublicationRejected("Le calendrier publié n'annonce pas les mêmes séances que le manifeste")
        return seasons

    def _prune(self) -> None:
        """Garde les dernières publications pour un retour en arrière. Les identifiants se trient par date."""
        releases = sorted((self.root / "releases").iterdir())
        for folder in releases[: -self._limits["keep_releases"]]:
            if folder != self.current_folder():
                shutil.rmtree(folder)

    def rollback(self, publication_id: str) -> Manifest:
        """Remet en service une publication conservée, après l'avoir relue."""
        folder = self.root / "releases" / publication_id
        if not (folder / "v1" / "manifest.json").exists():
            raise PublicationRejected(f"Publication inconnue : {publication_id}")
        manifest = Manifest.model_validate_json((folder / "v1" / "manifest.json").read_bytes())
        found = {entry.path: entry.sha256 for entry in self._inspect_release(folder)}
        if found != {entry.path: entry.sha256 for entry in manifest.files}:
            raise PublicationRejected(f"{publication_id} ne correspond plus à son manifeste")
        write_json(self.pointer, {"publication_id": publication_id, "published_at": manifest.published_at.isoformat()})
        return manifest

    def _inspect_release(self, folder: Path) -> list[FileEntry]:
        target = folder / "v1"
        return [
            self._entry(path.relative_to(target).as_posix(), path.read_bytes())[0]
            for path in sorted(target.rglob("*.json"))
            if path != target / "manifest.json"
        ]


def _event_folder(path: str) -> str | None:
    """Dossier du Grand Prix auquel appartient un fichier ; vide pour un fichier du catalogue."""
    parts = path.split("/")
    return "/".join(parts[:3]) if len(parts) > 3 else None


def _sources(registry: dict[str, SourceConfig], contents: dict[str, PublishedFile]) -> list[ManifestSource]:
    """Sources lues dans les fichiers eux-mêmes, dans l'ordre du registre."""
    found: dict[str, list[SourceRef]] = {}
    for content in contents.values():
        for reference in content.provenance.sources:
            found.setdefault(reference.provider, []).append(reference)
    listed = []
    for name, source in registry.items():
        if name in found:
            latest = max(found[name], key=lambda reference: reference.collected_at)
            listed.append(
                ManifestSource(
                    provider=name, documentation=source.documentation, licence=source.licence,
                    licence_url=source.licence_url, attribution=source.attribution, changes=list(source.changes),
                    version=latest.version, url=latest.url, collected_at=latest.collected_at,
                )
            )  # fmt: skip
    if len({source.licence for source in listed}) != 1:
        raise PublicationRejected("Une publication n'annonce qu'une licence : ses fichiers en portent plusieurs")
    return listed


def _disclaimer(sources: list[ManifestSource]) -> str:
    return DISCLAIMER + (", usage non commercial." if any("NC" in source.licence for source in sources) else ".")


def _kind(body: bytes) -> str:
    return json.loads(body)["kind"]


def _content(manifest: Manifest) -> Any:
    """Ce qui justifie une nouvelle publication : les fichiers, l'état des Grands Prix, le moteur. Pas les dates."""
    return (
        (manifest.engine_version, manifest.schema_version),
        [(entry.path, entry.sha256) for entry in manifest.files],
        [(item.event_id, tuple(item.sessions), item.status) for item in manifest.partitions],
    )
