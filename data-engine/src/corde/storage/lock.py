"""Verrou d'exécution : une seule commande écrit à la fois dans un dossier de données.

Le système le libère dès que le processus s'arrête, même brutalement : aucun verrou orphelin à nettoyer.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class AlreadyRunning(Exception):
    """Une autre exécution écrit déjà dans ce dossier."""


@contextmanager
def exclusive(folder: Path) -> Iterator[None]:
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".lock").open("a+b") as handle:
        try:
            _acquire(handle.fileno())
        except OSError as error:
            raise AlreadyRunning(f"Une autre commande `corde` écrit déjà dans {folder}") from error
        yield


if sys.platform == "win32":
    import msvcrt

    def _acquire(descriptor: int) -> None:
        msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)

else:
    import fcntl

    def _acquire(descriptor: int) -> None:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
