"""Exports autorisés : la part de la publication que les droits consignés permettent de mettre en ligne.

    publication/public/releases/<identifiant>/v1/...   fichiers autorisés, avec leur propre manifeste
    publication/public/current.json                    pointeur vers le dernier ensemble valide

Trois façons de les composer, selon les droits :

- Jolpica et OpenF1 autorisés : la publication entière, triée fichier par fichier ;
- F1DB autorisée : la chaîne historique, qui a ses propres Bronze, Silver et Gold et ne lit rien des deux autres ;
- Jolpica seule : Gold reconstruit sans aucune table d'OpenF1.

Ensuite, chaque fichier doit être autorisé par toutes ses sources, pour ce qu'il redistribue. Un ensemble ne reprend
jamais rien du précédent : les droits ont pu être retirés entre les deux.
"""

from __future__ import annotations

import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from corde import __version__
from corde.analytics.gold import build_gold, connect
from corde.config import Settings
from corde.ingestion.f1db import ReleaseBronze
from corde.models.publication import (
    FILE_KINDS,
    SCHEMA_VERSION,
    FileEntry,
    Manifest,
    Partition,
    PublishedFile,
    SeasonsIndex,
)
from corde.quality.checks import run_season_checks
from corde.web_exports.catalog import CatalogExporter
from corde.web_exports.release import CATALOG, PublicationRejected, PublicationResult, ReleaseStore


class PublicStore(ReleaseStore):
    def __init__(
        self, settings: Settings, now: Callable[[], datetime] = lambda: datetime.now(UTC), into: Path | None = None
    ) -> None:
        super().__init__(replace(settings, publication_dir=into or settings.publication_dir / "public"), now)
        self._settings = settings

    def _carry_over(
        self, target: Path, files: dict[str, PublishedFile], partitions: list[Partition]
    ) -> dict[str, Partition]:
        return {item.event_id: item for item in partitions}

    def _check(
        self, entries: list[FileEntry], contents: dict[str, PublishedFile], partitions: dict[str, Partition]
    ) -> list[int]:
        """Relit chaque fichier préparé : la règle de droit s'applique à ce qui est écrit, pas à ce qui était prévu."""
        if refused := sorted(path for path, content in contents.items() if not _is_open(self._settings, content)):
            raise PublicationRejected(f"{len(refused)} fichier(s) sans autorisation suffisante, dont {refused[0]}")
        return sorted({content.season for content in contents.values() if getattr(content, "season", None)})

    def _prune(self) -> None:
        """Aucun ancien ensemble n'est gardé : il peut contenir des fichiers dont le droit a été retiré."""
        for folder in (self.root / "releases").iterdir():
            if folder != self.current_folder():
                shutil.rmtree(folder)


def prepare_public(
    settings: Settings, now: Callable[[], datetime] = lambda: datetime.now(UTC), into: Path | None = None
) -> tuple[PublicationResult, dict[str, int]]:
    """Prépare les exports autorisés. Renvoie aussi le nombre de fichiers retenus, par type.

    `into` : autre dossier de sortie, pour une répétition qui ne doit pas se mêler aux vrais exports autorisés.
    """
    base = settings.public_base
    if not settings.authorized_sources:
        raise PublicationRejected("Aucune source autorisée dans config/sources.toml : aucun export n'est préparé")
    store = PublicStore(settings, now, into)
    if base == "f1db":
        return _publish_history(settings, store)
    if base is None:
        raise PublicationRejected(
            "Le calendrier et les identités viennent de Jolpica ou de F1DB : rien n'est publiable sans l'une des deux"
        )
    source = ReleaseStore(settings)
    folder, manifest = source.current_folder(), source.current()
    if folder is None or manifest is None:
        raise PublicationRejected("Aucune publication valide à trier")
    if poorer := _lost(store.current(), manifest):
        raise PublicationRejected(
            f"L'ensemble autorisé contient {poorer} de plus que la publication à trier : l'historique local est "
            "incomplet, le site perdrait des données"
        )
    if base == "complete":
        files = {
            entry.path: FILE_KINDS[entry.kind].model_validate_json((folder / "v1" / entry.path).read_bytes())
            for entry in manifest.files
        }
    else:
        files = _without_openf1(settings)
    files = {path: content for path, content in files.items() if _is_open(settings, content)}
    partitions = [item for item in manifest.partitions if f"seasons/{item.season}/{item.event_id}/event.json" in files]
    withheld: dict[str, int] = {}
    for entry in manifest.files:
        if entry.path not in files:
            withheld[entry.kind] = withheld.get(entry.kind, 0) + 1
    return store.publish(files, partitions), withheld


def _lost(online: Manifest | None, source: Manifest) -> str:
    """Ce que le site perdrait faute d'historique. Un droit retiré, lui, ne change pas la publication à trier."""
    if online is None:
        return ""
    events = {item.event_id for item in online.partitions} - {item.event_id for item in source.partitions}
    seasons = set(online.seasons) - set(source.seasons)
    return ", ".join([f"{len(events)} Grand(s) Prix"] * bool(events) + [f"{len(seasons)} saison(s)"] * bool(seasons))


def history_due(settings: Settings, version: str) -> str:
    """Pourquoi refaire les exports de F1DB ; vide si ceux en ligne viennent déjà de cette version et de ce moteur."""
    online = PublicStore(settings).current()
    if online is None:
        return "aucun export autorisé en place"
    used = next((source.version for source in online.sources if source.provider == "f1db"), None)
    if used != version:
        return f"F1DB {version} remplace {used or 'une autre source'}"
    if (online.engine_version, online.schema_version) != (__version__, SCHEMA_VERSION):
        return f"moteur {__version__}, contrat {SCHEMA_VERSION} : exports préparés par {online.engine_version}"
    return ""


def _publish_history(settings: Settings, store: PublicStore) -> tuple[PublicationResult, dict[str, int]]:
    """Exports de la chaîne F1DB. La licence relue doit être celle qui accompagne la version chargée."""
    stored = ReleaseBronze(settings.f1db.bronze_dir).current()
    if stored is None or not settings.f1db.gold_path.exists():
        raise PublicationRejected("Aucune donnée F1DB construite. Commencer par : corde f1db")
    proof = settings.sources["f1db"].authorization
    if proof is None or proof.text_version != stored.meta["licence_text"]:
        raise PublicationRejected(
            f"Le texte de licence de F1DB {stored.tag} n'est pas celui relu dans config/sources.toml : le relire avant "
            "toute mise en ligne"
        )
    files = _catalog(settings.f1db, settings.f1db.gold_path)
    foreign = {
        source.provider
        for content in files.values()
        for source in content.provenance.sources
        if source.provider != "f1db"
    }
    if foreign:
        raise PublicationRejected(f"La chaîne F1DB contient des données d'autres sources : {sorted(foreign)}")
    if not settings.f1db_pinned and (lost := _regressions(store.current_folder(), files)):
        raise PublicationRejected(f"La version {stored.tag} ferait perdre des résultats déjà en ligne : {lost}")
    opened = {path: content for path, content in files.items() if _is_open(settings, content)}
    withheld = Counter(content.kind for path, content in files.items() if path not in opened)
    return store.publish(opened, []), dict(withheld)


def _regressions(folder: Path | None, files: dict[str, PublishedFile]) -> str:
    """Saisons ou courses publiées que le nouvel ensemble n'aurait plus. Un droit retiré ne passe pas par ici."""
    path = folder / "v1" / CATALOG if folder else None
    index = files.get(CATALOG)
    if path is None or not path.exists() or not isinstance(index, SeasonsIndex):
        return ""
    before = SeasonsIndex.model_validate_json(path.read_bytes())
    found = {entry.season: entry.finished for entry in index.seasons}
    return ", ".join(
        f"{entry.season} ({found.get(entry.season, 0)} courses au lieu de {entry.finished})"
        for entry in before.seasons
        if found.get(entry.season, 0) < entry.finished
    )


def _without_openf1(settings: Settings) -> dict[str, PublishedFile]:
    path = build_gold(settings, target=settings.data_dir / "public" / "corde.duckdb", without_openf1=True)
    return _catalog(settings, path)


def _catalog(settings: Settings, path: Path) -> dict[str, PublishedFile]:
    with connect(path, read_only=True) as gold:
        exporter = CatalogExporter(gold, settings)
        for season in exporter.seasons:
            if blocking := run_season_checks(gold, season).blocking:
                raise PublicationRejected(f"season_{season} : contrôles en échec : {blocking[0].description}")
        return exporter.files({})


def _is_open(settings: Settings, content: PublishedFile) -> bool:
    return settings.may_publish(content.kind, {source.provider for source in content.provenance.sources})
