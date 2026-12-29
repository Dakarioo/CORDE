"""Extrait de F1DB pour les tests : les saisons demandées, et les seules tables dont le moteur dépend.

    uv run python scripts/make_f1db_fixture.py 2025 2026

Lit la version en service dans `data/f1db/bronze`. F1DB est sous licence CC BY 4.0 : l'extrait se versionne, avec son
attribution (tests/fixtures/README.md).
"""

from __future__ import annotations

import gzip
import io
import json
import sys
import tarfile

import polars as pl

from corde.config import Settings
from corde.ingestion.f1db import ReleaseBronze
from corde.models.f1db import FILES, PACKAGE, Tables, read_archive


def reduce(tables: Tables, seasons: set[int]) -> dict[str, pl.DataFrame]:
    races = tables["races"].filter(pl.col("year").is_in(list(seasons)))
    kept = {}
    for name, table in tables.items():
        if "raceId" in table.columns:
            table = table.filter(pl.col("raceId").is_in(races["id"].implode()))
        elif "year" in table.columns:
            table = table.filter(pl.col("year").is_in(list(seasons)))
        kept[name] = table
    for name, column in (("drivers", "driverId"), ("constructors", "constructorId"), ("circuits", "circuitId")):
        used = {key for table in kept.values() if column in table.columns for key in table[column]}
        kept[name] = kept[name].filter(pl.col("id").is_in(list(used)))
    return kept


def pack(version: str, tables: Tables, edit: dict[str, bytes] | None = None) -> bytes:
    """Même arborescence que l'archive officielle. Mêmes données, mêmes octets : aucune date n'y entre."""
    members = {PACKAGE: json.dumps({"name": "@f1db/csv", "version": version}).encode()}
    members |= {f"package/data/f1db-{name}.csv": tables[name].write_csv().encode() for name in FILES}
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as bundle:
        for name, body in sorted((members | (edit or {})).items()):
            entry = tarfile.TarInfo(name)
            entry.size = len(body)
            bundle.addfile(entry, io.BytesIO(body))
    return gzip.compress(raw.getvalue(), compresslevel=9, mtime=0)


if __name__ == "__main__":
    settings = Settings.load()
    stored = ReleaseBronze(settings.f1db.bronze_dir).current()
    if stored is None or not sys.argv[1:]:
        sys.exit(__doc__)
    version, tables = read_archive(stored.archive())
    path = settings.root / "tests" / "fixtures" / "f1db" / "f1db-csv.tgz"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pack(version, reduce(tables, {int(season) for season in sys.argv[1:]})))
    print(f"{path.name} : F1DB {version}, {path.stat().st_size / 1000:.0f} ko")
