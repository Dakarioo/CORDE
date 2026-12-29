"""Écrit entre deux repères ce que les rapports tirent du code et de la configuration :

- `reports/03_DATA_MODEL.md` : dictionnaire des tables Silver ;
- `reports/05_ANALYTICS_CATALOG.md` : définition des indicateurs, tirée de `config/metrics.toml`.

uv run python scripts/make_data_dictionary.py           # met à jour le rapport
uv run python scripts/make_data_dictionary.py --check   # code 1 s'il est périmé
"""

from __future__ import annotations

import sys

from corde.config import Settings
from corde.models.silver import TABLES, UTC_INSTANT, Column, Table

START, END = "<!-- dictionnaire : début (généré) -->", "<!-- dictionnaire : fin -->"
NAMES = {"openf1": "OpenF1", "jolpica": "Jolpica", "f1db": "F1DB"}


def _type(column: Column) -> str:
    return "instant UTC" if column.dtype == UTC_INSTANT else str(column.dtype)


def _null(column: Column) -> str:
    return "motivé" if column.explain_nulls else "oui" if column.nullable else "non"


def _bounds(column: Column) -> str:
    return "" if column.bounds is None else f"{column.bounds[0]} à {column.bounds[1]}"


def _table(table: Table) -> list[str]:
    scope = "saison" if table.scope == "season" else "Grand Prix"
    lines = [
        f"#### `{table.name}`",
        "",
        f"Une ligne : {table.grain}. Partition : {scope}. Clé : {', '.join(f'`{name}`' for name in table.key)}.",
        "",
        "| Colonne | Type | Unité | Vide admis | Plage | Description |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name, column in table.columns.items():
        cells = (f"`{name}`", _type(column), column.unit, _null(column), _bounds(column), column.description)
        lines.append(f"| {' | '.join(cells)} |".replace("  ", " "))
    return [*lines, ""]


def dictionary(settings: Settings) -> str:
    lines = ["### Autorité par donnée", "", "| Donnée | Autorité | Contrôle | Règle |", "| --- | --- | --- | --- |"]
    for domain, rule in settings.authority.items():
        check = NAMES.get(rule.get("check", ""), "aucun")
        lines.append(f"| `{domain}` | {NAMES[rule['authority']]} | {check} | {rule['rule']} |")
    lines += ["", "### Tables Silver", ""]
    for table in TABLES.values():
        lines += _table(table)
    return "\n".join(lines)


def metrics(settings: Settings) -> str:
    lines = []
    for text in settings.metrics.values():
        lines += [
            f"### {text['title']}",
            "",
            text["definition"],
            "",
            f"- Unité : {text['unit']}",
            f"- Exclusions : {text['exclusions']}",
            f"- Sources : {', '.join(NAMES[name] for name in text['sources'])}",
            f"- Limites : {text['limits']}",
            f"- Colonnes : {', '.join(f'`{field}`' for field in text['fields'])}",
            "",
        ]
    return "\n".join(lines)


GENERATED = {"03_DATA_MODEL.md": dictionary, "05_ANALYTICS_CATALOG.md": metrics}


def main() -> int:
    settings, outdated = Settings.load(), []
    for name, write in GENERATED.items():
        path = settings.root / "reports" / name
        text = path.read_text(encoding="utf-8")
        before, rest = text.split(START)
        updated = f"{before}{START}\n\n{write(settings)}\n{END}{rest.split(END)[1]}"
        if updated != text:
            outdated.append(name)
            if "--check" not in sys.argv:
                path.write_text(updated, encoding="utf-8", newline="\n")
    if "--check" in sys.argv:
        print(f"Périmés : {', '.join(outdated)}" if outdated else "Documentation générée à jour")
        return int(bool(outdated))
    print(f"Mis à jour : {', '.join(outdated) or 'rien'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
