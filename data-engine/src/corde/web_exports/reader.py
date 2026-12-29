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
        used = [source for name, source in sources.items() if any(row["provider"] == name for row in found)]
        if len({source.licence for source in used}) != 1:
            # Un fichier n'annonce qu'une licence : mêler deux textes différents demanderait de choisir à leur place.
            raise ValueError(f"Un même fichier mêlerait plusieurs licences : {sorted({s.licence for s in used})}")
        provenance = Provenance(
            sources=found,
            licence=used[0].licence,
            licence_url=used[0].licence_url,
            attribution=[source.attribution for source in used],
            changes=[text for source in used for text in source.changes],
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

    def season_origin(self, seasons: list[int], events: list[str] | None = None) -> dict[str, Any]:
        """Sources d'un fichier de saison ou d'un index. `events` : Grands Prix dont des mesures y entrent aussi.

        Les séances d'OpenF1 lues avec chaque saison n'y figurent pas : elles ne servent qu'à relier les identifiants
        des deux fournisseurs (table `xref`), et aucune valeur publiée n'en vient.
        """
        return self._origin(
            self.rows(
                """
                SELECT provider, resource, max(collected_at) AS collected_at, version, url FROM (
                    SELECT provider, resource, collected_at, version, url FROM silver.season_provenance
                    WHERE list_contains($1, season) AND (provider, resource) <> ('openf1', 'sessions')
                    UNION ALL
                    SELECT provider, resource, collected_at, NULL, NULL FROM silver.provenance
                    WHERE list_contains($2, event_id))
                GROUP BY ALL ORDER BY ALL
                """,
                seasons,
                events or [],
            )
        )

    def detailed_events(self, seasons: list[int]) -> list[str]:
        """Grands Prix de ces saisons dont les tours sont chargés."""
        rows = self.rows("SELECT DISTINCT event_id FROM dim_session WHERE list_contains(?, season) ORDER BY 1", seasons)
        return [row["event_id"] for row in rows]
