"""Répète la mise en ligne avec des accords fictifs, sans toucher au vrai registre des droits.

    python scripts/rehearse_public.py jolpica                      # Jolpica accorde tout, OpenF1 rien
    python scripts/rehearse_public.py jolpica openf1               # les deux accordent tout
    python scripts/rehearse_public.py jolpica openf1:laps,results  # OpenF1 n'accorde que deux catégories

Le résultat va dans `data/rehearsal`, ignoré de Git. Le site s'en sert avec `npm run build:rehearsal`, hors de `dist/`,
et le contrôle de mise en ligne refuse ce site. Rien ici ne peut donc être publié.
"""

from __future__ import annotations

import re
import shutil
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from corde.config import OWN_WORK, Settings
from corde.web_exports.public import prepare_public


def closed(registry: str) -> str:
    """Le registre sans aucun accord : une répétition ne s'appuie jamais sur les vrais."""
    registry = re.sub(r"(?ms)^\[\w+\.authorization\]\n.*?(?=^\[|\Z)", "", registry)
    return registry.replace("public_redistribution = true", "public_redistribution = false")


def rehearse(granted: dict[str, list[str]], settings: Settings, folder: Path) -> None:
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(settings.root / "config", folder / "config")
    path = folder / "config" / "sources.toml"
    lines, table = [], ""
    for line in closed(path.read_text(encoding="utf-8")).splitlines():
        table = line.strip("[]") if line.startswith("[") else table
        lines.append(
            "public_redistribution = true" if line.startswith("public_redistribution") and table in granted else line
        )
    today = datetime.now(UTC).date()
    for name, categories in granted.items():
        listed = ", ".join(f'"{category}"' for category in categories)
        lines += [
            "", f"[{name}.authorization]", f"categories = [{listed}]", 'basis = "reply"',
            'reference = "RÉPÉTITION : aucun accord réel"', f"obtained_on = {today}", 'verified_by = "répétition"',
            'conditions = "aucune : essai local, à ne pas publier"',
        ]  # fmt: skip
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    rehearsed = replace(settings, root=folder)
    result, withheld = prepare_public(rehearsed, into=folder / "publication" / "public")
    size = sum(entry.bytes for entry in result.manifest.files) / 1e6
    print(f"Répétition : {len(result.manifest.files)} fichiers, {size:.1f} Mo, dans {folder}")
    print(f"  Grands Prix détaillés : {len(result.manifest.partitions)}")
    print(f"  retenus : {sum(withheld.values())} fichiers, {', '.join(sorted(withheld)) or 'aucun type'}")


if __name__ == "__main__":
    settings = Settings.load()
    every = [category for category in settings.categories if category != OWN_WORK]
    asked = dict(argument.partition(":")[::2] for argument in sys.argv[1:])
    if not asked or asked.keys() - settings.sources.keys():
        sys.exit(__doc__)
    accords = {name: listed.split(",") if listed else every for name, listed in asked.items()}
    rehearse(accords, settings, settings.data_dir / "rehearsal")
