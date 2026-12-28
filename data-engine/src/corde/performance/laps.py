"""Comparaison de deux tours : secteurs chronométrés, écart progressif estimé et profils de conduite."""

from __future__ import annotations

from datetime import date
from typing import Any

from corde.analytics.clock import shift
from corde.analytics.gold import Run, load_runs
from corde.analytics.telemetry import KMH_TO_M_PER_MS, NotEnoughSamples, TracePoint, compare, slower
from corde.performance.analysis import Analysis, NoData, UnknownSubject
from corde.performance.base import Base, Row, rounded


class LapAnalyses(Base):
    def compare_laps(
        self,
        event: str | date,
        session: str,
        driver_a: str,
        driver_b: str,
        lap_a: int | None = None,
        lap_b: int | None = None,
        *,
        points: int | None = None,
    ) -> Analysis:
        """Deux tours d'une séance : secteurs mesurés, puis écart progressif estimé si la télémétrie est chargée.

        Sans numéro, le meilleur tour valide du pilote est retenu. A et B peuvent être deux tours du même pilote.
        """
        found, a, b = self.event(event), self.driver(driver_a), self.driver(driver_b)
        session_id = f"{found['event_id']}_{session}"
        laps = [self._lap(session_id, who["driver_id"], lap) for who, lap in ((a, lap_a), (b, lap_b))]
        if [lap["lap_number"] for lap in laps][:1] * 2 == [lap["lap_number"] for lap in laps] and a == b:
            raise UnknownSubject("Il faut deux tours différents")
        first, second = laps
        sectors = [
            {
                "sector": str(number), "a_ms": first[f"sector{number}_ms"], "b_ms": second[f"sector{number}_ms"],
                "delta_ms": _minus(second[f"sector{number}_ms"], first[f"sector{number}_ms"]),
            }
            for number in (1, 2, 3)
        ]  # fmt: skip
        gap = second["lap_time_ms"] - first["lap_time_ms"]
        results: Row = {
            "laps": [_described(lap) for lap in laps], "lap_time_delta_ms": gap,
            "lap_time_delta_pct": rounded(100 * gap / first["lap_time_ms"]), "sectors": sectors, "telemetry": None,
        }  # fmt: skip
        warnings = []
        if any(lap["track_status"] != "green" for lap in laps):
            warnings.append("Au moins un des deux tours n'est pas sous drapeau vert.")
        if any(lap["is_deleted"] for lap in laps):
            warnings.append("Au moins un des deux temps a été annulé par la direction de course.")
        if first["compound"] != second["compound"]:
            warnings.append(f"Gommes différentes : {first['compound']} et {second['compound']}.")
        sums = [lap["lap_time_ms"] - sum(lap[f"sector{n}_ms"] or 0 for n in (1, 2, 3)) for lap in laps]
        tolerance = self._settings.pipeline["quality"]["sector_sum_tolerance_ms"]
        if any(abs(rest) > tolerance for rest in sums):
            warnings.append("Secteurs manquants ou incohérents : ils ne font pas le temps du tour.")
        try:
            results["telemetry"] = self._aligned(found["event_id"], session_id, laps, points, warnings)
        except (NoData, NotEnoughSamples) as error:
            warnings.append(f"Pas d'écart progressif : {error}.")
        return self._analysis(
            "compare_laps", {"event_id": found["event_id"], "session": session, "season": found["season"]}, [a, b],
            results, warnings, [], [], [
                "Temps du tour et secteurs : chronométrage de la source, sans estimation.",
                "Écart progressif : la vitesse est intégrée en distance, puis les tours sont recalés sur les fins de "
                "secteur chronométrées. L'écart est la différence de temps à même position, jamais une différence de "
                "vitesses. Il est exact aux repères, estimé entre eux.",
                "Rééchantillonnage : vitesse interpolée linéairement, pédales et rapport maintenus à "
                "la dernière mesure, "
                "aucune valeur dans un trou de plus de `max_telemetry_gap_ms`.",
                "Horloge de chaque tour vérifiée par les coordonnées aux lignes de chronométrage.",
                "Incertitude locale : `coordinate_gap_p90_m` divisé par la vitesse de la voiture la plus lente.",
            ],
            {"laps": 2}, event_ids=[found["event_id"]],
        )  # fmt: skip

    def _lap(self, session_id: str, driver_id: str, number: int | None) -> Row:
        rows = self.rows(
            """SELECT * FROM fact_lap WHERE session_id = $1 AND driver_id = $2 AND lap_time_ms IS NOT NULL
            AND CASE WHEN $3 IS NULL THEN NOT is_deleted ELSE lap_number = $3 END
            ORDER BY lap_time_ms, lap_number LIMIT 1""",
            session_id, driver_id, number,
        )  # fmt: skip
        if not rows:
            wanted = "aucun tour valide" if number is None else f"tour {number} absent ou non chronométré"
            raise UnknownSubject(f"{session_id}, {driver_id} : {wanted}")
        return rows[0]

    def _aligned(
        self, event_id: str, session_id: str, laps: list[Row], points: int | None, warnings: list[str]
    ) -> dict[str, Any]:
        runs = {
            (run.driver_id, run.lap_number): run
            for run in load_runs(self._gold, event_id)
            if run.session_id == session_id
        }
        clocks = {
            (row["driver_id"], row["lap_number"]): row
            for row in self.rows("SELECT * FROM fact_telemetry_clock WHERE session_id = ?", session_id)
        }
        chosen: list[Run] = []
        for lap in laps:
            key = (lap["driver_id"], lap["lap_number"])
            if key not in runs:
                available = ", ".join(f"{driver} tour {number}" for driver, number in sorted(runs)) or "aucun"
                raise NoData(f"télémétrie du tour {key[1]} de {key[0]} non chargée (disponibles : {available})")
            chosen.append(runs[key])
        keys = [(run.driver_id, run.lap_number) for run in chosen]
        sampled = [
            shift(run.lap, clocks[key]["offset_ms"]) if key in clocks else run.lap
            for run, key in zip(chosen, keys, strict=True)
        ]
        if missing := [f"{driver} tour {number}" for driver, number in keys if (driver, number) not in clocks]:
            warnings.append(f"Horloge non vérifiée ({', '.join(missing)}) : un décalage de 0,1 à 1 s reste possible.")
        options = self._settings.pipeline
        limit = options["quality"]["max_telemetry_gap_ms"]
        comparison = compare(sampled, points or options["telemetry"]["grid_points"], limit)
        delta = comparison.delta(1)
        trace_a, trace_b = comparison.traces
        uncertainty = self.uncertainty(session_id)
        if comparison.drift_before_anchoring_ms is None:
            warnings.append(
                "Tours non recalés faute de secteurs : l'écart progressif peut être faux de plus de 100 ms."
            )
        elif not uncertainty:
            warnings.append("Incertitude non chiffrée : trop peu de tours échantillonnés dans la séance.")
        margin = uncertainty["coordinate_gap_p90_m"] if uncertainty else None
        if odd := self._odd_sectors(session_id, keys):
            margin = None
            warnings.append(
                f"Distance estimée peu crédible ({', '.join(odd)}) : l'écart progressif est faux entre les repères."
            )
        if gaps := sum(value is None for value in delta):
            warnings.append(f"{gaps} position(s) sur {len(delta)} sans écart : trou de mesure, non comblé.")
        return {
            "uncertainty": uncertainty,
            "drift_before_anchoring_ms": rounded(comparison.drift_before_anchoring_ms, 1),
            "clocks": [_clock(clocks.get(key)) for key in keys],
            "extremes": _extremes(trace_a, trace_b, delta, margin),
            "series": {
                "position": [round(point.position, 5) for point in trace_a],
                "delta_ms": [None if value is None else round(value) for value in delta],
                **{
                    side: {
                        "elapsed_ms": [round(point.elapsed_ms) for point in trace],
                        "speed_kmh": [rounded(point.speed_kmh, 1) for point in trace],
                        "throttle_pct": [point.throttle_pct for point in trace],
                        "brake_pct": [point.brake_pct for point in trace],
                        "gear": [point.gear for point in trace],
                        "max_rpm": [point.rpm for point in trace],
                    }
                    for side, trace in (("a", trace_a), ("b", trace_b))
                },
            },
            "profiles": [self._profile(session_id, *key) for key in keys],
        }

    def uncertainty(self, session_id: str) -> Row | None:
        rows = self.rows(
            "SELECT * EXCLUDE (session_id) FROM mart_telemetry_uncertainty WHERE session_id = ?", session_id
        )
        return rows[0] and {name: rounded(value, 1) for name, value in rows[0].items()} if rows else None

    def _odd_sectors(self, session_id: str, keys: list[tuple[str, int]]) -> list[str]:
        """Secteurs dont la longueur estimée s'éloigne trop de celle des autres tours du Grand Prix."""
        rows = self.rows(
            "SELECT * FROM mart_telemetry_sector WHERE session_id = ? AND NOT is_consistent ORDER BY ALL", session_id
        )
        return [
            f"secteur {row['sector']} du tour {row['lap_number']} de {row['driver_id']}, {row['length_gap_pct']:+.1f} %"
            for row in rows
            if (row["driver_id"], row["lap_number"]) in keys
        ]

    def driving(self, session_id: str, driver_id: str, lap_number: int) -> tuple[list[Row], list[Row], Row]:
        """Freinages, répartition par rapport et par vitesse, et profil d'un tour échantillonné."""
        zones, shares, profile = (
            self.rows(
                f"""SELECT * EXCLUDE (session_id, driver_id, lap_number) FROM {table}
                WHERE session_id = ? AND driver_id = ? AND lap_number = ? ORDER BY ALL""",
                session_id,
                driver_id,
                lap_number,
            )
            for table in ("mart_braking_zone", "mart_lap_distribution", "mart_driving_profile")
        )
        return zones, shares, profile[0]

    def _profile(self, session_id: str, driver_id: str, lap_number: int) -> Row:
        zones, shares, profile = self.driving(session_id, driver_id, lap_number)
        base = self.rows(
            """SELECT * EXCLUDE (session_id, driver_id, lap_number, intervals, lap_time_ms) FROM mart_telemetry_lap
            WHERE session_id = ? AND driver_id = ? AND lap_number = ?""",
            session_id,
            driver_id,
            lap_number,
        )[0]
        named = {"driver_id": driver_id, "lap": lap_number}
        return {**named, **base, **profile, "braking_zones": zones, "distribution": shares}


def _described(lap: Row) -> Row:
    names = ("driver_id", "lap_time_ms", "compound", "tyre_age_laps", "track_status", "is_deleted", "qualifying_phase")
    return {"lap": lap["lap_number"], **{name: lap[name] for name in names}}


def _clock(row: Row | None) -> Row | None:
    return row and {"offset_ms": round(row["offset_ms"], 1), "spread_ms": round(row["spread_ms"], 1)}


def _extremes(
    trace_a: list[TracePoint], trace_b: list[TracePoint], delta: list[float | None], margin_m: float | None
) -> list[Row]:
    """Plus grande avance et plus grand retard de B, avec leur position et ce que vaut l'écart face à l'incertitude.

    L'alignement se trompe de quelques mètres, à peu près autant partout. En temps, la même erreur pèse trois fois plus
    à 100 km/h qu'à 300 : l'incertitude est donc celle de l'endroit, pas une moyenne du tour.
    """
    known = [
        (value, a.position, slower(a, b))
        for value, a, b in zip(delta, trace_a, trace_b, strict=True) if value is not None
    ]  # fmt: skip
    found = []
    for name, (value, position, speed) in (("b_most_ahead", min(known)), ("b_most_behind", max(known))):
        local = None if margin_m is None or not speed else margin_m / speed / KMH_TO_M_PER_MS
        found.append(
            {
                "kind": name, "position": round(position, 4), "delta_ms": round(value),
                "uncertainty_ms": local and round(local),
                "exceeds_uncertainty": None if local is None else abs(value) > local,
            }
        )  # fmt: skip
    return found


def _minus(value: int | None, reference: int | None) -> int | None:
    return None if value is None or reference is None else value - reference
