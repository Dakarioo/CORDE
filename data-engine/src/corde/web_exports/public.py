"""Exports autorisés : la part de la publication que les droits consignés permettent de mettre en ligne.

    publication/public/releases/<identifiant>/v1/...   fichiers autorisés, avec leur propre manifeste
    publication/public/current.json                    pointeur vers le dernier ensemble valide

Deux barrières. Sans accord d'OpenF1, Gold est reconstruit sans aucune de ses tables : ses valeurs ne peuvent pas se
glisser dans un total ou une moyenne. Ensuite, chaque fichier doit être autorisé par toutes ses sources, pour ce qu'il
redistribue. Un ensemble ne reprend jamais rien du précédent : les droits ont pu être retirés entre les deux.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from corde.analytics.gold import build_gold, connect
from corde.config import Settings
from corde.models.publication import FILE_KINDS, FileEntry, Manifest, Partition, PublishedFile
from corde.quality.checks import run_season_checks
from corde.web_exports.catalog import CatalogExporter
from corde.web_exports.release import PublicationRejected, PublicationResult, ReleaseStore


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
    authorized = settings.authorized_sources
    if not authorized:
        raise PublicationRejected("Aucune source autorisée dans config/sources.toml : aucun export n'est préparé")
    if "jolpica" not in authorized:
        raise PublicationRejected("Le calendrier et les identités viennent de Jolpica : rien n'est publiable sans lui")
    source = ReleaseStore(settings)
    folder, manifest = source.current_folder(), source.current()
    if folder is None or manifest is None:
        raise PublicationRejected("Aucune publication valide à trier")
    store = PublicStore(settings, now, into)
    if poorer := _lost(store.current(), manifest):
        raise PublicationRejected(
            f"L'ensemble autorisé contient {poorer} de plus que la publication à trier : l'historique local est "
            "incomplet, le site perdrait des données"
        )
    if "openf1" in authorized:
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


def _without_openf1(settings: Settings) -> dict[str, PublishedFile]:
    path = build_gold(settings, target=settings.data_dir / "public" / "corde.duckdb", without_openf1=True)
    with connect(path, read_only=True) as gold:
        exporter = CatalogExporter(gold, settings)
        for season in exporter.seasons:
            if blocking := run_season_checks(gold, season).blocking:
                raise PublicationRejected(f"season_{season} : contrôles en échec : {blocking[0].description}")
        return exporter.files({})


def _is_open(settings: Settings, content: PublishedFile) -> bool:
    return settings.may_publish(content.kind, {source.provider for source in content.provenance.sources})
