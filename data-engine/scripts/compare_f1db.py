"""Compare F1DB à Jolpica sur les saisons que les deux couvrent, sans rien corriger de part ni d'autre.

    uv run python scripts/compare_f1db.py            # 2023 à la dernière saison commune

Lit les tables Silver déjà construites (`corde refresh` et `corde f1db`), sans aucune requête. Le détail des écarts
reste dans `data/f1db/comparison.json`, ignoré de Git car il contient des valeurs de Jolpica. La sortie ne donne que des
comptes.
"""

from __future__ import annotations

import sys
from dataclasses import asdict

from corde.config import Settings
from corde.quality.reconcile import compare_values, match_identities
from corde.storage.files import write_json
from corde.storage.lake import Lake


def seasons(lake: Lake) -> set[int]:
    return {int(path.parent.name.removeprefix("season=")) for path in lake.files("event")}


if __name__ == "__main__":
    settings = Settings.load()
    reference, candidate = Lake(settings.silver_dir), Lake(settings.f1db.silver_dir)
    common = sorted(seasons(reference) & seasons(candidate))
    if not common:
        sys.exit("Aucune saison commune : lancer d'abord `corde refresh` et `corde f1db`")
    matches = match_identities(reference, candidate, common)
    tables, fields = compare_values(reference, candidate, common)
    print(f"Saisons {common[0]} à {common[-1]}\n\n### Identités\n\n| Entité | Prouvées | Sans correspondance |")
    print("| --- | ---: | ---: |")
    for entity in ("driver", "constructor", "circuit"):
        found = [match.is_proven for match in matches if match.entity == entity]
        print(f"| `{entity}` | {sum(found)} | {len(found) - sum(found)} |")
    print("\n### Lignes\n\n| Table | Communes | Jolpica seule | F1DB seule |\n| --- | ---: | ---: | ---: |")
    for name in dict.fromkeys(item.table for item in tables):
        rows = [item for item in tables if item.table == name]
        counts = (
            sum(item.common for item in rows),
            *(sum(len(getattr(r, n)) for r in rows) for n in ("missing", "extra")),
        )
        print(f"| `{name}` | {' | '.join(f'{count:,}'.replace(',', ' ') for count in counts)} |")
    print("\n### Valeurs\n\n| Champ | Comparées | Égales | Différentes | Jolpica seule | F1DB seule |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for item in fields:
        counts = (item.compared, item.equal, item.different, item.only_reference, item.only_candidate)
        print(f"| `{item.table}.{item.column}` | {' | '.join(f'{count:,}'.replace(',', ' ') for count in counts)} |")
    path = settings.f1db.data_dir / "comparison.json"
    detail = {"identities": matches, "rows": tables, "values": fields}
    write_json(path, {"seasons": common} | {name: [asdict(item) for item in items] for name, items in detail.items()})
    print(f"\nDétail : {path}")
