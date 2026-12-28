"""Analyses d'une course : rythme, relais, gommes et stratégies."""

from __future__ import annotations

from collections import Counter
from datetime import date

from corde.analytics.statistics import autocorrelation, effective_size
from corde.performance.analysis import Analysis, Exclusion, NoData
from corde.performance.base import RELATIVE, SELECTION, UNKNOWN_TO_SOURCES, Base, Row, rounded


class RaceAnalyses(Base):
    def analyze_race_pace(self, event: str | date) -> Analysis:
        """Rythme de chaque pilote avant et après filtrage, régularité, écart aux qualifications et au coéquipier."""
        found = self.event(event)
        session_id = self._race(found["event_id"])
        filters: dict[str, Row] = {}
        for row in self.rows("SELECT * EXCLUDE (session_id) FROM mart_lap_filter WHERE session_id = ?", session_id):
            filters.setdefault(row.pop("driver_id"), {})[row.pop("filter")] = row
        relative = self.rows(
            """SELECT p.* EXCLUDE (session_id), m.detrended_stddev_ms, m.best_ms, q.gap_pct AS qualifying_gap_pct,
                rank() OVER (ORDER BY relative_pace_pct) AS race_pace_rank, q.position AS qualifying_position
            FROM mart_relative_pace p JOIN mart_race_pace m USING (session_id, driver_id)
            LEFT JOIN fact_season_qualifying q ON q.event_id = ? AND q.driver_id = p.driver_id
            WHERE p.session_id = ? AND p.is_reliable ORDER BY relative_pace_pct, driver_id""",
            found["event_id"], session_id,
        )  # fmt: skip
        laps = self._pace_laps(session_id)
        drivers = [
            row | {
                "filters": filters[row["driver_id"]],
                "autocorrelation": rounded(autocorrelation(laps[row["driver_id"]])),
                "effective_observations": rounded(effective_size(laps[row["driver_id"]]), 1),
            }
            for row in relative
        ]  # fmt: skip
        teammates = []
        for pair in self.rows(
            """SELECT constructor_id, min(driver_id) AS a, max(driver_id) AS b FROM fact_race_result
            WHERE session_id = ? GROUP BY ALL HAVING count(*) = 2 ORDER BY 1""", session_id,
        ):  # fmt: skip
            pairs = self._paired_laps(session_id, pair["a"], pair["b"])
            if pairs:
                teammates.append(
                    {
                        "constructor_id": pair["constructor_id"], "driver_a": pair["a"], "driver_b": pair["b"],
                        "paired_laps": len(pairs),
                        "delta_pct": self._within([row["delta_pct"] for row in pairs], pairs),
                    }
                )  # fmt: skip
        exclusions = self._lap_exclusions(session_id)
        warnings = [UNKNOWN_TO_SOURCES, *self._race_context(session_id)]
        missing = set(filters) - {row["driver_id"] for row in relative}
        if missing:
            warnings.append(f"Trop peu de tours comparables pour : {', '.join(sorted(missing))}.")
        if len(teammates) > 1:
            warnings.append(
                f"{len(teammates)} paires testées : à 95 %, une sur vingt environ s'écarte de zéro par hasard."
            )
        timed = sum(row.get("timed", {}).get("laps", 0) for row in filters.values())
        return self._analysis(
            "analyze_race_pace", {"event_id": found["event_id"], "session": "R", "season": found["season"]},
            self._people([row["driver_id"] for row in relative]),
            {"drivers": drivers, "teammates": teammates}, warnings, exclusions, [],
            [
                SELECTION, RELATIVE,
                "`filters` montre le même pilote sur tous les tours chronométrés, sans les tours "
                "perturbés, puis sans les "
                "tours très lents.",
                "Régularité `detrended_stddev_ms` : écart type des temps une fois retirée la "
                "tendance de chaque relais.",
                "`effective_observations` : nombre de tours indépendants équivalents, les tours "
                "successifs se ressemblant.",
                *self._interval_method("blocs de tours consécutifs d'un même relais"),
            ],
            {"timed_laps": timed, "retained_laps": sum(map(len, laps.values()))}, event_ids=[found["event_id"]],
        )  # fmt: skip

    def analyze_stints(self, event: str | date, driver: str | None = None) -> Analysis:
        """Relais d'une course : rythme, évolution interne, écart au relais précédent, comparaison des gommes."""
        found = self.event(event)
        session_id, who = self._race(found["event_id"]), self.driver(driver)["driver_id"] if driver else None
        stints = self.rows(
            """SELECT s.* EXCLUDE (session_id, residual_ss), e.* EXCLUDE (session_id, driver_id, stint_number)
            FROM mart_stint s LEFT JOIN mart_stint_evolution e USING (session_id, driver_id, stint_number)
            WHERE session_id = $1 AND ($2 IS NULL OR driver_id = $2) ORDER BY driver_id, stint_number""",
            session_id, who,
        )  # fmt: skip
        if not stints:
            raise NoData(f"Aucun relais pour {who} dans {session_id}")
        compounds = self.rows(
            "SELECT * EXCLUDE (session_id) FROM mart_compound_pace WHERE session_id = ? ORDER BY compound", session_id
        )
        pairs = self.rows(
            "SELECT * EXCLUDE (session_id) FROM mart_compound_pair WHERE session_id = ? ORDER BY ALL", session_id
        )
        minimum = self._settings.pipeline["quality"]["min_laps_for_pace"]
        short = sum((row["relative_laps"] or 0) < minimum for row in stints)
        warnings = [
            "La pente d'un relais mêle usure, carburant, piste et gestion : ce n'est pas une mesure de dégradation.",
            *self._race_context(session_id),
        ]
        if few := [f"{row['compound_a']}/{row['compound_b']}" for row in pairs if row["drivers"] < 5]:
            warnings.append(f"Moins de cinq pilotes ont utilisé les deux gommes : {', '.join(few)}.")
        return self._analysis(
            "analyze_stints", {"event_id": found["event_id"], "session": "R", "season": found["season"]},
            self._people(sorted({row["driver_id"] for row in stints})),
            {"stints": stints, "compounds": compounds, "compound_pairs": pairs}, warnings,
            [Exclusion(reason="relais_trop_court_pour_une_tendance", count=short),
             *self._lap_exclusions(session_id, who)],
            [],
            [
                SELECTION, RELATIVE,
                "`early_to_late_pct` : dernier tiers du relais moins premier tiers, rythme relatif. "
                "Positif : le pilote perd "
                "du temps face au peloton.",
                "`compound_pairs` ne retient que les pilotes ayant roulé avec les deux gommes, pour "
                "neutraliser la voiture.",
            ],
            {"stints": len(stints), "relative_laps": sum(row["relative_laps"] or 0 for row in stints)},
            event_ids=[found["event_id"]],
        )  # fmt: skip

    def compare_strategies(self, event: str | date) -> Analysis:
        """Stratégies d'une course : enchaînements, arrêts, arrivée face à la grille, coéquipiers aux choix opposés."""
        found = self.event(event)
        session_id = self._race(found["event_id"])
        drivers = self.rows(
            """SELECT d.* EXCLUDE (session_id, stop_laps), d.stop_laps AS stop_lap, s.stint_laps, s.pit_lane_total_ms
            FROM mart_strategy_detail d JOIN mart_strategy s USING (session_id, driver_id)
            WHERE session_id = ? ORDER BY rank""", session_id,
        )  # fmt: skip
        groups = self.rows(
            "SELECT * EXCLUDE (session_id) FROM mart_strategy_group WHERE session_id = ? ORDER BY "
            "drivers DESC, sequence",
            session_id,
        )
        by_team: dict[str, list[Row]] = {}
        for row in drivers:
            by_team.setdefault(row["constructor_id"], []).append(row)
        opposed = []
        for team, pair in sorted(by_team.items()):
            if len(pair) == 2 and all(row["outcome"] == "classified" for row in pair):
                a, b = sorted(pair, key=lambda row: row["driver_id"])
                if a["sequence"] != b["sequence"]:
                    opposed.append(
                        {
                            "constructor_id": team, "driver_a": a["driver_id"], "driver_b": b["driver_id"],
                            "sequence_a": a["sequence"], "sequence_b": b["sequence"],
                            "a": _strategy(a), "b": _strategy(b),
                        }
                    )  # fmt: skip
        season = self.rows(
            "SELECT * EXCLUDE (season) FROM mart_strategy_season WHERE season = ? ORDER BY stops", found["season"]
        )
        expectation = self.rows(
            "SELECT * EXCLUDE (season) FROM mart_grid_expectation WHERE season = ?", found["season"]
        )[0]
        out = Counter(row["outcome"] for row in drivers if row["outcome"] != "classified")
        warnings = [
            "Aucune cause n'est établie : le niveau de la voiture, la grille, le trafic, les "
            "neutralisations et la gestion "
            "des gommes diffèrent entre pilotes et influencent à la fois le choix et le résultat.",
            *self._race_context(session_id),
        ]
        if any(row["drivers"] < 3 for row in groups):
            warnings.append("Certains groupes réunissent moins de trois pilotes : ils ne décrivent qu'eux-mêmes.")
        return self._analysis(
            "compare_strategies", {"event_id": found["event_id"], "session": "R", "season": found["season"]},
            self._people([row["driver_id"] for row in drivers]),
            {"drivers": drivers, "groups": groups, "teammates_with_different_strategies": opposed,
             "season_by_stops": season, "grid_expectation": expectation},
            warnings, [Exclusion(reason=name, count=count) for name, count in sorted(out.items())], [found["season"]],
            [
                "Arrivée attendue : droite ajustée entre grille et arrivée chez les classés de la saison. "
                "`places_vs_expected` positif : mieux que cette droite. C'est une description, pas une prévision.",
                "Regroupement de saison limité aux courses sèches, sans suspension, aux relais tous identifiés.",
                "Coéquipiers aux stratégies différentes : la comparaison la plus proche à voiture comparable.",
            ],
            {"drivers": len(drivers)}, event_ids=[found["event_id"]],
        )  # fmt: skip


def _strategy(row: Row) -> Row:
    return {
        name: row[name] for name in ("stops", "stop_lap", "grid", "rank", "places_vs_expected", "relative_pace_pct")
    }
