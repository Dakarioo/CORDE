"""Comparaisons de pilotes et d'écuries, appariées par Grand Prix."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from itertools import pairwise
from statistics import median

from corde.analytics.statistics import bootstrap_difference, outliers, sign_test
from corde.performance.analysis import Analysis, Exclusion, NoData, UnknownSubject
from corde.performance.base import CAR_AND_DRIVER, RELATIVE, SELECTION, Base, Row, interval, rounded


class DriverAnalyses(Base):
    def compare_drivers(
        self,
        season: int,
        driver_a: str,
        driver_b: str,
        *,
        event: str | date | None = None,
        circuit: str | None = None,
        until: int | None = None,
    ) -> Analysis:
        """Deux pilotes sur une saison, un circuit ou un seul Grand Prix ; `until` étend la période à une autre saison.

        Seules les courses où les deux ont pris le départ sont comparées.
        """
        a, b = self.driver(driver_a), self.driver(driver_b)
        if a["driver_id"] == b["driver_id"]:
            raise UnknownSubject("Il faut deux pilotes différents")
        seasons = list(range(season, (until or season) + 1))
        only = self.event(event)["event_id"] if event else None
        place = self.circuit(circuit)["circuit_id"] if circuit else None
        rows, exclusions = self._common_events(a["driver_id"], b["driver_id"], seasons, only, place)
        results, warnings = self._duel(rows, exclusions)
        if any(row["constructor_a"] != row["constructor_b"] for row in rows):
            warnings.insert(0, CAR_AND_DRIVER)
        return self._analysis(
            "compare_drivers",
            {"seasons": seasons, "event_id": only, "circuit_id": place, "events": [row["event_id"] for row in rows]},
            [a, b], results, warnings, exclusions, seasons,
            [
                "Appariement par Grand Prix : seules comptent les courses où les deux pilotes ont pris le départ.",
                "Qualifications : écart sur la dernière phase où les deux ont un temps.",
                "Rythme : médiane, par course, des écarts entre les deux pilotes au même numéro de tour, tours retenus "
                "des deux côtés et même état de piste.",
                SELECTION, *self._interval_method("Grands Prix entiers"),
            ],
            {"events": len(rows), "paired_laps": sum(row["paired_laps"] for row in rows)},
        )  # fmt: skip

    def compare_teammates(self, season: int, constructor: str) -> Analysis:
        """Toutes les paires de pilotes ayant couru ensemble pour une écurie pendant la saison."""
        team = self.constructor(constructor)
        drivers = self.rows(
            """SELECT a.driver_id AS a, b.driver_id AS b, count(*) AS races FROM mart_driver_event a
            JOIN mart_driver_event b USING (event_id, constructor_id)
            WHERE a.season = ? AND constructor_id = ? AND a.driver_id < b.driver_id AND a.outcome <> 'did_not_start'
                AND b.outcome <> 'did_not_start' GROUP BY ALL ORDER BY races DESC, a, b""",
            season, team["constructor_id"],
        )  # fmt: skip
        if not drivers:
            raise NoData(f"Aucune course commune pour {team['constructor_id']} en {season}")
        exclusions: list[Exclusion] = []
        pairs, warnings, laps = [], [], 0
        for pair in drivers:
            rows, missing = self._common_events(pair["a"], pair["b"], [season], team=team["constructor_id"])
            exclusions += missing
            found, notes = self._duel(rows, exclusions)
            pairs.append({"driver_a": pair["a"], "driver_b": pair["b"], **found})
            warnings += [f"{pair['a']} et {pair['b']} : {note}" for note in notes]
            laps += sum(row["paired_laps"] for row in rows)
        return self._analysis(
            "compare_teammates", {"season": season}, [team], {"pairs": pairs}, warnings, exclusions, [season],
            [
                "Même écurie, même course : la voiture est la plus proche possible, sans être garantie identique.",
                SELECTION, *self._interval_method("Grands Prix entiers"),
            ],
            {"pairs": len(pairs), "paired_laps": laps},
        )  # fmt: skip

    def compare_driver_seasons(self, driver: str, seasons: Sequence[int]) -> Analysis:
        """Un pilote d'une saison à l'autre, avec des grandeurs qui gardent leur sens quand le barème change."""
        who, wanted = self.driver(driver), sorted(seasons)
        trends = self.rows(
            "SELECT * EXCLUDE (driver_id) FROM mart_driver_trend WHERE driver_id = ? AND list_contains(?, season) "
            "ORDER BY season", who["driver_id"], wanted,
        )  # fmt: skip
        if not trends:
            raise NoData(f"{who['driver_id']} : aucune course entre {wanted[0]} et {wanted[-1]}")
        events = self.rows(
            "SELECT * FROM mart_driver_event WHERE driver_id = ? AND list_contains(?, season) ORDER BY event_id",
            who["driver_id"], wanted,
        )  # fmt: skip
        by_season = {year: [row for row in events if row["season"] == year] for year in wanted}
        changes = []
        for before, after in pairwise(wanted):
            change: Row = {"from_season": str(before), "to_season": str(after)}
            for name in ("qualifying_gap_pct", "relative_pace_pct"):
                samples = [
                    [[row[name]] for row in by_season[year] if row[name] is not None] for year in (before, after)
                ]
                change[name] = interval(bootstrap_difference(*samples, **self._draw()))
            changes.append(change)
        warnings = self._incomplete(wanted)
        if len({team for row in trends for team in row["constructors"]}) > 1:
            warnings.append("Le pilote a changé d'écurie : l'évolution mêle le pilote et la voiture.")
        warnings += _missing_seasons(wanted, trends)
        return self._analysis(
            "compare_driver_seasons", {"seasons": wanted}, [who], {"seasons": trends, "changes": changes}, warnings,
            [Exclusion(reason="rythme_non_charge", count=sum(row["relative_pace_pct"] is None for row in events))],
            wanted,
            [
                "Points recalculés avec le barème commun de `parameters.points_scale`, sprints exclus.",
                "Écart de qualifications : au meilleur temps de la dernière phase disputée.", RELATIVE,
                "Évolution : différence des médianes de deux saisons, dont les courses ne sont pas appariées.",
                *self._interval_method("Grands Prix entiers"),
            ],
            {"events": len(events)},
        )  # fmt: skip

    def compare_constructors(self, constructor_a: str, constructor_b: str, seasons: Sequence[int]) -> Analysis:
        a, b, wanted = self.constructor(constructor_a), self.constructor(constructor_b), sorted(seasons)
        keys = [a["constructor_id"], b["constructor_id"]]
        trends = self.rows(
            "SELECT * FROM mart_constructor_trend WHERE list_contains(?, constructor_id) AND list_contains(?, season) "
            "ORDER BY season, constructor_id", keys, wanted,
        )  # fmt: skip
        cars = self.rows(
            """SELECT event_id, constructor_id, min(qualifying_gap_pct) AS qualifying_gap_pct,
                min(relative_pace_pct) FILTER (has_reliable_pace) AS relative_pace_pct
            FROM mart_driver_event WHERE list_contains(?, constructor_id) AND list_contains(?, season)
            GROUP BY ALL ORDER BY ALL""", keys, wanted,
        )  # fmt: skip
        best: dict[str, dict[str, Row]] = {key: {} for key in keys}
        for row in cars:
            best[row["constructor_id"]][row["event_id"]] = row
        common = sorted(best[keys[0]].keys() & best[keys[1]].keys())
        if not common:
            raise NoData(f"Aucune course commune à {keys[0]} et {keys[1]} sur {wanted}")
        gaps = {}
        for name in ("qualifying_gap_pct", "relative_pace_pct"):
            pairs = [(best[keys[0]][event][name], best[keys[1]][event][name]) for event in common]
            gaps[name] = self._paired(second - first for first, second in pairs if None not in (first, second))
        return self._analysis(
            "compare_constructors", {"seasons": wanted, "events": common}, [a, b],
            {"seasons": trends, "best_car_gap": gaps},
            ["Les points ne mesurent pas la vitesse de la voiture : fiabilité, stratégie et pilotes comptent aussi.",
             *self._incomplete(wanted)],
            [], wanted,
            [
                "Écart apparié, course par course, entre les meilleures voitures des deux écuries.", RELATIVE,
                "Points recalculés avec le barème commun de `parameters.points_scale`, sprints exclus.",
                *self._interval_method("Grands Prix entiers"),
            ],
            {"events": len(common)},
        )  # fmt: skip

    def _common_events(
        self,
        a: str,
        b: str,
        seasons: list[int],
        event: str | None = None,
        circuit: str | None = None,
        team: str | None = None,
    ) -> tuple[list[Row], list[Exclusion]]:
        rows = self.rows(
            """
            WITH scope AS (
                SELECT m.* FROM mart_driver_event m JOIN dim_event e USING (event_id)
                WHERE list_contains($1, m.season) AND ($2 IS NULL OR m.event_id = $2)
                    AND ($3 IS NULL OR e.circuit_id = $3) AND ($4 IS NULL OR m.constructor_id = $4)
            )
            SELECT event_id, a.constructor_id AS constructor_a, b.constructor_id AS constructor_b,
                a.grid AS grid_a, b.grid AS grid_b, a.finish AS finish_a, b.finish AS finish_b,
                a.outcome AS outcome_a, b.outcome AS outcome_b, a.rank AS rank_a, b.rank AS rank_b,
                a.points AS points_a, b.points AS points_b, a.common_points AS common_a, b.common_points AS common_b,
                a.qualifying_position AS qualifying_a, b.qualifying_position AS qualifying_b,
                CASE WHEN qa.q3_ms IS NOT NULL AND qb.q3_ms IS NOT NULL THEN 100.0 * (qb.q3_ms / qa.q3_ms - 1)
                    WHEN qa.q2_ms IS NOT NULL AND qb.q2_ms IS NOT NULL THEN 100.0 * (qb.q2_ms / qa.q2_ms - 1)
                    WHEN qa.q1_ms IS NOT NULL AND qb.q1_ms IS NOT NULL THEN 100.0 * (qb.q1_ms / qa.q1_ms - 1)
                END AS qualifying_delta_pct
            FROM scope a FULL JOIN (FROM scope WHERE driver_id = $6) b USING (event_id)
            LEFT JOIN fact_season_qualifying qa ON qa.event_id = a.event_id AND qa.driver_id = $5
            LEFT JOIN fact_season_qualifying qb ON qb.event_id = b.event_id AND qb.driver_id = $6
            WHERE a.driver_id = $5 OR a.driver_id IS NULL ORDER BY event_id
            """,
            seasons, event, circuit, team, a, b,
        )  # fmt: skip
        both = [row for row in rows if _started(row["outcome_a"]) and _started(row["outcome_b"])]
        exclusions = []
        if absent := len(rows) - len(both):
            exclusions.append(Exclusion(reason="un_seul_des_deux_pilotes_au_depart", count=absent))
        if not both:
            raise NoData(f"Aucune course commune à {a} et {b} dans ce périmètre")
        found: dict[str, list[Row]] = {}
        for lap in self.rows(
            """
            SELECT split_part(session_id, '_R', 1) AS event_id, a.stint_number AS stint_a, b.stint_number AS stint_b,
                100.0 * (b.lap_time_ms / a.lap_time_ms - 1) AS delta_pct, b.lap_time_ms - a.lap_time_ms AS delta_ms
            FROM fact_pace_lap a JOIN fact_pace_lap b USING (session_id, lap_number, condition)
            WHERE a.driver_id = ? AND b.driver_id = ? AND a.exclusion IS NULL AND b.exclusion IS NULL
            ORDER BY session_id, lap_number
            """,
            a, b,
        ):  # fmt: skip
            found.setdefault(lap["event_id"], []).append(lap)
        for row in both:
            row["pairs"] = found.get(row["event_id"], [])
            row["paired_laps"] = len(row["pairs"])
        if missing := sum(not row["pairs"] for row in both):
            exclusions.append(Exclusion(reason="rythme_non_charge_ou_sans_tour_commun", count=missing))
        return both, exclusions

    def _duel(self, rows: list[Row], exclusions: list[Exclusion]) -> tuple[Row, list[str]]:
        minimum = self._settings.pipeline["quality"]["min_laps_for_pace"]
        classified = [row for row in rows if row["outcome_a"] == row["outcome_b"] == "classified"]
        qualified = [row for row in rows if None not in (row["qualifying_a"], row["qualifying_b"])]
        ahead = {
            "qualifying": [row["qualifying_b"] - row["qualifying_a"] for row in qualified],
            "race": [row["rank_b"] - row["rank_a"] for row in classified],
        }
        events = [
            {
                "event_id": row["event_id"],
                "a": {name: row[f"{name}_a"] for name in ("grid", "finish", "outcome", "points")},
                "b": {name: row[f"{name}_b"] for name in ("grid", "finish", "outcome", "points")},
                "qualifying_delta_pct": rounded(row["qualifying_delta_pct"]),
                "paired_laps": row["paired_laps"],
                "race_pace_delta_pct": rounded(median(pair["delta_pct"] for pair in row["pairs"]))
                if row["paired_laps"] >= minimum else None,
            }
            for row in rows
        ]  # fmt: skip
        paces = [row["race_pace_delta_pct"] for row in events if row["race_pace_delta_pct"] is not None]
        results: Row = {
            "summary": {side: _totals(rows, side) for side in ("a", "b")},
            "head_to_head": {
                name: {
                    "events": len(gaps),
                    "a_ahead": sum(gap > 0 for gap in gaps), "b_ahead": sum(gap < 0 for gap in gaps),
                    "sign_probability": rounded(sign_test(gaps)),
                }
                for name, gaps in ahead.items()
            },
            "qualifying_delta_pct": self._paired(
                row["qualifying_delta_pct"] for row in rows if row["qualifying_delta_pct"] is not None
            ),
            "race_pace_delta_pct": self._paired(paces),
            "events": events,
        }  # fmt: skip
        if len(rows) == 1 and rows[0]["pairs"]:
            pairs = rows[0]["pairs"]
            results["race_pace_delta_within_event_pct"] = self._within([pair["delta_pct"] for pair in pairs], pairs)
        if not_classified := len(rows) - len(classified):
            exclusions.append(Exclusion(reason="un_pilote_non_classe_hors_duel_de_course", count=not_classified))
        warnings = []
        if len(paces) < len(rows):
            warnings.append(f"Rythme de course connu pour {len(paces)} Grand(s) Prix sur {len(rows)}.")
        if len(paces) < self._settings.pipeline["comparison"]["min_groups"] and len(rows) > 1:
            warnings.append("Trop peu de Grands Prix pour un intervalle sur le rythme : estimation seule.")
        limit = self._settings.pipeline["comparison"]["outlier_limit"]
        gaps = [
            (row["event_id"], row["qualifying_delta_pct"]) for row in events if row["qualifying_delta_pct"] is not None
        ]
        if odd := [gaps[index][0] for index in outliers([gap for _, gap in gaps], limit)]:
            warnings.append(f"Écarts de qualifications atypiques, conservés : {', '.join(odd)}.")
        return results, warnings


def _started(outcome: str | None) -> bool:
    return outcome not in (None, "did_not_start")


def _totals(rows: list[Row], side: str) -> Row:
    finishes = [row[f"rank_{side}"] for row in rows if row[f"outcome_{side}"] == "classified"]
    return {
        "races": len(rows),
        "classified": len(finishes),
        "wins": finishes.count(1),
        "podiums": sum(rank <= 3 for rank in finishes),
        "median_finish": median(finishes) if finishes else None,
        "points": sum(row[f"points_{side}"] for row in rows),
        "common_points": sum(row[f"common_{side}"] for row in rows),
    }


def _missing_seasons(wanted: list[int], trends: list[Row]) -> list[str]:
    missing = [str(year) for year in wanted if year not in {row["season"] for row in trends}]
    return [f"Aucune course du pilote en {', '.join(missing)}."] if missing else []
