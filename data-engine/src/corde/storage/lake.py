"""Couche Silver : une partition Parquet par table et par Grand Prix (ou saison), toujours remplacée en entier.

Remplacer au lieu d'ajouter rend les chargements idempotents : relancer ne duplique rien. Chaque écriture compare
d'abord la partition à la précédente ; si rien n'a changé, le fichier n'est pas touché.
"""

from __future__ import annotations

import io
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import polars as pl

from corde.models.silver import TABLES
from corde.storage.files import write_atomic

# Avancent à chaque contrôle sans que la donnée change : ne comptent pas comme une modification.
CLOCKS = {"checked_at"}
MAX_CELLS = 50


class SchemaMismatch(Exception):
    pass


@dataclass(frozen=True)
class Change:
    """Différence entre une partition et celle qu'elle remplace."""

    rows: int
    inserted: int
    updated: int = 0
    deleted: int = 0
    is_first: bool = False
    cells: list[dict[str, Any]] = field(default_factory=list)  # au plus MAX_CELLS cellules modifiées


class Lake:
    def __init__(self, root: Path) -> None:
        self.root = root

    def _path(self, table: str, season: int, event: str | None) -> Path:
        folder = self.root / table / f"season={season}"
        if TABLES[table].scope == "event":
            if event is None:
                raise ValueError(f"{table} est partitionnée par Grand Prix")
            folder /= f"event={event}"
        return folder / "data.parquet"

    def write(self, table: str, frame: pl.DataFrame, *, season: int, event: str | None = None) -> Change:
        definition = TABLES[table]
        if dict(frame.schema) != {name: _instance(dtype) for name, dtype in definition.schema.items()}:
            raise SchemaMismatch(f"{table} : {dict(frame.schema)} au lieu de {definition.schema}")
        path = self._path(table, season, event)
        frame = frame.sort(definition.key)
        previous = pl.read_parquet(path) if path.exists() else None
        if previous is not None and previous.equals(frame):
            return Change(frame.height, 0)
        buffer = io.BytesIO()
        frame.write_parquet(buffer, compression="zstd", statistics=True)
        write_atomic(path, buffer.getvalue())
        return _compare(previous, frame, list(definition.key))

    def read(self, table: str, *, season: int, event: str | None = None) -> pl.DataFrame:
        path = self._path(table, season, event)
        return pl.read_parquet(path) if path.exists() else pl.DataFrame(schema=TABLES[table].schema)

    def files(self, table: str) -> list[Path]:
        """Partitions d'une table. Une colonne facultative plus récente que le fichier se lira vide."""
        files = sorted((self.root / table).rglob("data.parquet"))
        required = {name for name, column in TABLES[table].columns.items() if not column.nullable}
        for path in files:
            if missing := required - set(pl.read_parquet_schema(path)):
                raise SchemaMismatch(
                    f"{table}, {path.parent.name} : colonnes {sorted(missing)} ajoutées au modèle depuis l'écriture. "
                    "Reconstruire depuis Bronze : corde export --from-bronze"
                )
        return files


def _compare(previous: pl.DataFrame | None, current: pl.DataFrame, key: list[str]) -> Change:
    if previous is None:
        return Change(current.height, current.height, is_first=True)
    # Une clé en double est un défaut que les contrôles signaleront : elle ne doit pas gonfler ces comptages.
    old, new = previous.unique(key, keep="first"), current.unique(key, keep="first", maintain_order=True)
    inserted, deleted = new.join(old, on=key, how="anti"), old.join(new, on=key, how="anti")
    columns = [name for name in current.columns if name not in key and name not in CLOCKS]
    # Une colonne ajoutée au modèle se compare à du vide.
    old = old.with_columns(pl.lit(None).cast(current.schema[name]).alias(name) for name in columns if name not in old)
    pairs = new.join(old, on=key, how="inner", suffix="_before", maintain_order="left")
    differs = [pl.col(name).ne_missing(pl.col(f"{name}_before")) for name in columns]
    updated = pairs.filter(pl.any_horizontal(differs)) if differs else pairs.clear()
    cells = [cell for _, cell in zip(range(MAX_CELLS), _cells(updated, key, columns), strict=False)]
    return Change(current.height, inserted.height, updated.height, deleted.height, cells=cells)


def _cells(updated: pl.DataFrame, key: list[str], columns: list[str]) -> Iterator[dict[str, Any]]:
    for row in updated.iter_rows(named=True):
        for name in columns:
            if row[name] != row[f"{name}_before"]:
                identity = "|".join(str(row[part]) for part in key)
                yield {"key": identity, "column": name, "before": row[f"{name}_before"], "after": row[name]}


def _instance(dtype: pl.DataType | type[pl.DataType]) -> pl.DataType:
    return dtype() if isinstance(dtype, type) else dtype
