"""Conserve la publication entre deux exécutions de GitHub Actions, dans les fichiers joints d'une Release.

    python scripts/publication_store.py restore   # avant l'actualisation
    python scripts/publication_store.py save      # après une publication réussie

`restore` ne repart de zéro que si la Release n'existe pas. Toute autre erreur l'arrête : sans l'archive précédente,
l'exécution remplacerait le site par un jeu de données amputé. `save` dépose l'archive sous un nouveau nom avant de
retirer les plus anciennes, il en reste donc toujours une complète.
"""

from __future__ import annotations

import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

TAG = "data-publication"
KEEP = 5
NOTES = "Archives techniques de la publication CORDE (fichiers web, sans données brutes). Gérées automatiquement."

Gh = Callable[..., str]


class GhError(Exception):
    pass


def run_gh(*arguments: str) -> str:
    done = subprocess.run(["gh", *arguments], capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise GhError(done.stderr.strip() or f"gh {arguments[0]} : code {done.returncode}")
    return done.stdout


def _release_exists(gh: Gh) -> bool:
    try:
        gh("api", f"repos/{{owner}}/{{repo}}/releases/tags/{TAG}")
    except GhError as error:
        if "HTTP 404" in str(error):
            return False
        raise
    return True


def _archives(gh: Gh) -> list[str]:
    """Archives de la plus ancienne à la plus récente : leur nom commence par la date."""
    names = gh("release", "view", TAG, "--json", "assets", "--jq", ".assets[].name").split()
    return sorted(name for name in names if name.startswith("publication-") and name.endswith(".tar.gz"))


def restore(folder: Path, gh: Gh = run_gh) -> str:
    if not _release_exists(gh):
        return "Aucune publication conservée : première exécution"
    archives = _archives(gh)
    if not archives:
        raise GhError(f"La Release {TAG} existe mais ne contient aucune archive. La supprimer pour repartir de zéro.")
    with tempfile.TemporaryDirectory() as temporary:
        gh("release", "download", TAG, "--pattern", archives[-1], "--dir", temporary)
        with tarfile.open(Path(temporary) / archives[-1]) as archive:
            archive.extractall(folder, filter="data")
    return f"Publication reprise de {archives[-1]}"


def save(folder: Path, gh: Gh = run_gh, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> str:
    name = f"publication-{now():%Y%m%dT%H%M%SZ}.tar.gz"
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / name
        with tarfile.open(path, "w:gz") as archive:
            for item in ("current.json", "releases"):
                archive.add(folder / item, arcname=item)
        if not _release_exists(gh):
            gh("release", "create", TAG, "--title", "Données publiées", "--notes", NOTES, "--prerelease")
        gh("release", "upload", TAG, str(path))
    for old in _archives(gh)[:-KEEP]:
        gh("release", "delete-asset", TAG, old, "--yes")
    return f"Publication conservée dans {name}"


if __name__ == "__main__":
    action = {"restore": restore, "save": save}[sys.argv[1]]
    try:
        print(action(Path(__file__).resolve().parents[1] / "publication"))
    except GhError as error:
        sys.exit(f"ÉCHEC : {error}")
