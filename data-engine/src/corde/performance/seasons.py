"""Analyses d'un circuit, d'une saison et de plusieurs saisons."""

from __future__ import annotations

from collections.abc import Sequence

from corde.analytics.statistics import bootstrap_difference, spearman
from corde.performance.analysis import Analysis, Exclusion, NoData
from corde.performance.base import RELATIVE, Base, Row, interval, rounded


class SeasonAnalyses(Base):
    def analyze_circuit(self, circuit: str) -> Analysis:
        place = self.circuit(circuit)
        key = place["circuit_id"]
        editions = self.rows(
            """SELECT m.* EXCLUDE (circuit_id), p.* EXCLUDE (circuit_id, season, event_id)
            FROM mart_circuit_event m LEFT JOIN mart_circuit_profile p USING (event_id)
            WHERE m.circuit_id = ? ORDER BY m.season, m.event_id""", key,
        )  # fmt: skip
        if not editions:
            raise NoData(f"Aucune course disputée sur {key} dans les saisons chargées")
        drivers = self.rows(
            "SELECT * EXCLUDE (circuit_id, points) FROM mart_circuit WHERE circuit_id = ? ORDER BY "
            "events DESC, driver_id",
            key,
        )
        seasons = [row["season"] for row in editions]
        detailed = sum(row["neutralised_laps_pct"] is not None for row in editions)
        warnings = [f"{len(editions)} édition(s) chargée(s), dont {detailed} avec tours et télémétrie."]
        warnings.append(
            "Les changements de tracé ne sont pas connus des sources : un temps plus bas n'est pas un progrès."
        )
        if any(row["had_wet_tyres"] for row in editions):
            warnings.append("Au moins une édition a vu des pneus pluie : ses temps ne se comparent pas aux autres.")
        return self._analysis(
            "analyze_circuit", {"seasons": seasons}, [place], {"editions": editions, "drivers": drivers}, warnings, [],
            seasons,
            [
                "Écarts exprimés en pourcentage du meilleur temps de l'édition, comparables d'une année à l'autre.",
                "Temps de stand : médiane des arrêts sous drapeau vert.",
                "`grid_finish_correlation` : corrélation des rangs de grille et d'arrivée des pilotes classés.",
            ],
            {"editions": len(editions)}, event_ids=[row["event_id"] for row in editions],
        )  # fmt: skip

    def analyze_season(self, season: int) -> Analysis:
        drivers = self.rows(
            "SELECT * EXCLUDE (season) FROM mart_driver_trend WHERE season = ? ORDER BY common_points DESC, driver_id",
            season,
        )
        if not drivers:
            raise NoData(f"Aucun résultat pour {season}")
        constructors = self.rows(
            """SELECT * EXCLUDE (season) FROM mart_constructor_trend WHERE season = ?
            ORDER BY common_points DESC, constructor_id""", season,
        )  # fmt: skip
        halves = self._halves(season)
        # Trois pilotes au moins par course, sinon une corrélation de rangs ne veut rien dire.
        links = []
        for row in self.rows(
            """SELECT event_id, list(qualifying_position ORDER BY driver_id) AS qualifying,
                list(rank ORDER BY driver_id) AS finish FROM mart_driver_event
            WHERE season = ? AND outcome = 'classified' AND qualifying_position IS NOT NULL GROUP BY ALL ORDER BY 1""",
            season,
        ):
            links.append({"event_id": row["event_id"], "drivers": len(row["finish"]),
                          "spearman": rounded(spearman(row["qualifying"], row["finish"]))})  # fmt: skip
        strategies = self.rows(
            "SELECT * EXCLUDE (season) FROM mart_strategy_season WHERE season = ? ORDER BY stops", season
        )
        coverage = self._coverage([season])[0]
        return self._analysis(
            "analyze_season", {"season": season}, self._people([row["driver_id"] for row in drivers]),
            {"coverage": coverage, "drivers": drivers, "constructors": constructors, "form": halves,
             "qualifying_to_finish": links, "strategies_by_stops": strategies},
            self._incomplete([season]),
            [Exclusion(reason="grand_prix_sans_detail", count=coverage["races_known"] - coverage["events_detailed"])],
            [season],
            [
                "Points recalculés avec le barème commun de `parameters.points_scale`, sprints exclus.", RELATIVE,
                "`form` compare la seconde moitié des courses disputées par le pilote à la première.",
                "Corrélation de rangs entre qualifications et arrivée : une association, calculée course par course.",
                *self._interval_method("Grands Prix entiers"),
            ],
            {"races": coverage["races_known"]},
        )  # fmt: skip

    def analyze_history(self, seasons: Sequence[int] | None = None) -> Analysis:
        """Trajectoires des pilotes et des écuries sur plusieurs saisons."""
        loaded = [row["season"] for row in self.rows("SELECT season FROM dim_season ORDER BY 1")]
        wanted = sorted(seasons) if seasons else loaded
        if missing := set(wanted) - set(loaded):
            raise NoData(f"Saison(s) non chargée(s) : {sorted(missing)}")
        tables = {
            name: self.rows(
                f"SELECT * FROM mart_{name}_trend WHERE list_contains(?, season) ORDER BY {name}_id, season", wanted
            )
            for name in ("driver", "constructor")
        }
        results = {
            f"{name}s": [
                {f"{name}_id": key, "seasons": [
                    {column: value for column, value in row.items() if column != f"{name}_id"}
                    for row in rows if row[f"{name}_id"] == key
                ]}
                for key in dict.fromkeys(row[f"{name}_id"] for row in rows)
            ]
            for name, rows in tables.items()
        }  # fmt: skip
        coverage = self._coverage(wanted)
        return self._analysis(
            "analyze_history", {"seasons": wanted}, [], {"coverage": coverage, **results},
            [*self._incomplete(wanted), "Une écurie renommée reste une entité distincte : aucune source ne décrit la "
             "filiation."],
            [Exclusion(reason="grand_prix_sans_detail",
                       count=sum(row["races_known"] - row["events_detailed"] for row in coverage))],
            wanted,
            ["Points recalculés avec le barème commun de `parameters.points_scale`, sprints exclus.", RELATIVE],
            {"races": sum(row["races_known"] for row in coverage)},
        )  # fmt: skip

    def _halves(self, season: int) -> list[Row]:
        events: dict[str, list[Row]] = {}
        for row in self.rows(
            """SELECT driver_id, qualifying_gap_pct, relative_pace_pct FROM mart_driver_event
            WHERE season = ? AND outcome <> 'did_not_start' ORDER BY driver_id, event_id""",
            season,
        ):
            events.setdefault(row["driver_id"], []).append(row)
        found = []
        for driver_id, rows in events.items():
            middle = len(rows) // 2
            change: Row = {"driver_id": driver_id, "races": len(rows)}
            for name in ("qualifying_gap_pct", "relative_pace_pct"):
                halves = [
                    [[row[name]] for row in part if row[name] is not None] for part in (rows[:middle], rows[middle:])
                ]
                change[name] = interval(bootstrap_difference(*halves, **self._draw()))
            found.append(change)
        return found
