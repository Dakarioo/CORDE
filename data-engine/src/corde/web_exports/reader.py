"""Lecture de Gold et provenance des fichiers, communes aux exports de Grand Prix et de saison."""

from __future__ import annotations

from typing import Any

import duckdb

from corde.config import Settings
from corde.models.publication import Provenance


class GoldReader:
    def __init__(self, gold: duckdb.DuckDBPyConnection, settings: Settings) -> None:
        self._gold = gold
        self._settings = settings

    def rows(self, sql: str, *params: Any) -> list[dict[str, Any]]:
        cursor = self._gold.execute(sql, list(params))
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]

    def _origin(self, found: list[dict[str, Any]]) -> dict[str, Any]:
        """Champs de provenance d'un fichier. `found` : fournisseur, ressource et date de collecte."""
        sources = self._settings.sources
        used = [name for name in sources if any(row["provider"] == name for row in found)]
        reference = sources[used[0]]
        provenance = Provenance(
            sources=found,
            licence=reference.licence,
            licence_url=reference.licence_url,
            attribution=[sources[name].attribution for name in used],
        )
        return {"data_updated_at": max(row["collected_at"] for row in found), "provenance": provenance}

    def event_origin(self, event_id: str, scopes: str) -> dict[str, Any]:
        """Sources d'un fichier de Grand Prix. `scopes` : motif SQL LIKE sur la portée de la collecte."""
        return self._origin(
            self.rows(
                """
                SELECT provider, resource, max(collected_at) AS collected_at FROM silver.provenance
                WHERE event_id = ? AND scope LIKE ? GROUP BY ALL ORDER BY ALL
                """,
                event_id,
                scopes,
            )
        )

    def season_origin(self, seasons: list[int]) -> dict[str, Any]:
        """Sources d'un fichier de saison ou d'un index."""
        return self._origin(
            self.rows(
                """
                SELECT provider, resource, max(collected_at) AS collected_at FROM silver.season_provenance
                WHERE list_contains(?, season) GROUP BY ALL ORDER BY ALL
                """,
                seasons,
            )
        )
