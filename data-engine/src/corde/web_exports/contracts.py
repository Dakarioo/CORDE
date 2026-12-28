"""Écrit les JSON Schema des fichiers publiés, à partir des modèles qui servent à les valider."""

from __future__ import annotations

import json
from pathlib import Path

from corde.models.publication import FILE_KINDS, Manifest


def schemas() -> dict[str, str]:
    models = {**FILE_KINDS, "manifest": Manifest}
    return {
        f"{kind}.schema.json": json.dumps(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                **model.model_json_schema(mode="serialization"),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
        for kind, model in models.items()
    }


def write_contracts(folder: Path) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in schemas().items():
        (folder / name).write_text(text, encoding="utf-8", newline="\n")
    return sorted(schemas())


def outdated_contracts(folder: Path) -> list[str]:
    return [
        name
        for name, text in schemas().items()
        if not (folder / name).exists() or (folder / name).read_text(encoding="utf-8") != text
    ]
