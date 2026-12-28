"""Écritures atomiques : un lecteur voit l'ancien fichier ou le nouveau, jamais un fichier tronqué."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def write_atomic(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temporary.write_bytes(content)
    os.replace(temporary, path)


def write_json(path: Path, payload: Any, *, compact: bool = False) -> bytes:
    options: dict[str, Any] = {"separators": (",", ":")} if compact else {"indent": 2}
    content = json.dumps(payload, ensure_ascii=False, sort_keys=not compact, **options).encode("utf-8")
    write_atomic(path, content)
    return content


def read_json(path: Path) -> Any:
    return json.loads(path.read_bytes())
