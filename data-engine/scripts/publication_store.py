"""Conserve la publication entre deux exécutions de GitHub Actions, dans les fichiers joints d'une Release.

    python scripts/publication_store.py restore            # avant l'actualisation
    python scripts/publication_store.py save               # après une publication réussie
    python scripts/publication_store.py restore --public   # exports autorisés, avant la construction du site
    python scripts/publication_store.py save --public      # exports autorisés, après `corde public`

`restore` ne repart de zéro que si la Release n'existe pas. Toute autre erreur l'arrête : sans l'archive précédente,
l'exécution remplacerait le site par un jeu de données amputé. `save` dépose l'archive sous un nouveau nom avant de
retirer les plus anciennes, il en reste donc toujours une complète.

Une Release est publique, comme le dépôt. La publication complète n'y va que si toutes les sources l'autorisent. Les
exports autorisés n'y gardent qu'une archive : les précédentes peuvent contenir des fichiers dont le droit a été retiré.
Ce script ne juge pas les droits et n'a besoin d'aucun paquet : le workflow du site le lance avec le Python du système.
"""

from __future__ import annotations

import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple


class Shelf(NamedTuple):
    tag: str
    title: str
    notes: str
    keep: int


COMPLETE = Shelf(
    "data-publication",
    "Données publiées",
    "Archives techniques de la publication CORDE (fichiers web, sans données brutes). Gérées automatiquement.",
    keep=5,
)
PUBLIC = Shelf(
    "data-public",
    "Exports autorisés",
    "Exports dont la licence ou l'accord du fournisseur permet la mise en ligne. Licence, attributions et "
    "modifications : fichier `manifest.json` de l'archive. Projet non officiel. Gérés automatiquement.",
    keep=1,
)

Gh = Callable[..., str]


class GhError(Exception):
    pass


def run_gh(*arguments: str) -> str:
    done = subprocess.run(["gh", *arguments], capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise GhError(done.stderr.strip() or f"gh {arguments[0]} : code {done.returncode}")
    return done.stdout


def _release_exists(gh: Gh, shelf: Shelf) -> bool:
    try:
        gh("api", f"repos/{{owner}}/{{repo}}/releases/tags/{shelf.tag}")
    except GhError as error:
        if "HTTP 404" in str(error):
            return False
        raise
    return True


def _archives(gh: Gh, shelf: Shelf) -> list[str]:
    """Archives de la plus ancienne à la plus récente : leur nom commence par la date."""
    names = gh("release", "view", shelf.tag, "--json", "assets", "--jq", ".assets[].name").split()
    return sorted(name for name in names if name.startswith("publication-") and name.endswith(".tar.gz"))


def restore(folder: Path, gh: Gh = run_gh, shelf: Shelf = COMPLETE) -> str:
    if not _release_exists(gh, shelf):
        return f"Release {shelf.tag} absente, rien à reprendre : première exécution"
    archives = _archives(gh, shelf)
    if not archives:
        raise GhError(
            f"La Release {shelf.tag} existe mais ne contient aucune archive. La supprimer pour repartir de zéro."
        )
    with tempfile.TemporaryDirectory() as temporary:
        gh("release", "download", shelf.tag, "--pattern", archives[-1], "--dir", temporary)
        with tarfile.open(Path(temporary) / archives[-1]) as archive:
            archive.extractall(folder, filter="data")
    return f"Publication reprise de {archives[-1]}"


def save(
    folder: Path,
    gh: Gh = run_gh,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    shelf: Shelf = COMPLETE,
) -> str:
    name = f"publication-{now():%Y%m%dT%H%M%SZ}.tar.gz"
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / name
        with tarfile.open(path, "w:gz") as archive:
            for item in ("current.json", "releases"):
                archive.add(folder / item, arcname=item)
        if not _release_exists(gh, shelf):
            gh("release", "create", shelf.tag, "--title", shelf.title, "--notes", shelf.notes, "--prerelease")
        gh("release", "upload", shelf.tag, str(path))
    for old in _archives(gh, shelf)[: -shelf.keep]:
        gh("release", "delete-asset", shelf.tag, old, "--yes")
    return f"Publication conservée dans {name}"


if __name__ == "__main__":
    action = {"restore": restore, "save": save}[sys.argv[1]]
    publication = Path(__file__).resolve().parents[1] / "publication"
    is_public = "--public" in sys.argv[2:]
    try:
        print(action(publication / "public" if is_public else publication, shelf=PUBLIC if is_public else COMPLETE))
    except GhError as error:
        sys.exit(f"ÉCHEC : {error}")
