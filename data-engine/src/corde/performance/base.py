"""Socle des analyses : lecture de Gold, recherche des sujets, intervalles et enveloppe des résultats."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date
from typing import Any, Self

from corde import __version__
from corde.analytics.gold import connect
from corde.analytics.statistics import Interval, blocks, bootstrap
from corde.config import Settings
from corde.performance.analysis import Analysis, Exclusion, NoData, UnknownSubject, day_of, units_of
from corde.web_exports.reader import GoldReader

Row = dict[str, Any]
CAR_AND_DRIVER = "Écuries différentes : l'écart mêle la voiture et le pilote, sans pouvoir les séparer."
RELATIVE = (
    "Rythme relatif : temps du tour rapporté à la médiane des tours retenus du peloton au même "
    "numéro de tour et sur le "
    "même état de piste (sec ou mouillé). Négatif : plus rapide que la voiture médiane."
)
SELECTION = (
    "Tours écartés du rythme : incomplets, premier tour, voiture de sécurité réelle ou virtuelle, "
    "drapeau rouge, entrée "
    "et sortie des stands, tours très lents pour le pilote sur cet état de piste."
)
UNKNOWN_TO_SOURCES = "Trafic, carburant embarqué, consignes et réglages ne sont pas connus des sources."


class Base(GoldReader):
    @classmethod
    def open(cls, settings: Settings) -> Self:
        if not settings.gold_path.exists():
            raise NoData(f"Base Gold absente ({settings.gold_path}) : lancer d'abord une collecte")
        return cls(connect(settings.gold_path, read_only=True), settings)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._gold.close()

    def _pace_laps(self, session_id: str) -> dict[str, list[float]]:
        found: dict[str, list[float]] = {}
        for row in self.rows(
            """SELECT driver_id, relative_pct FROM fact_pace_lap WHERE session_id = ? AND relative_pct IS NOT NULL
            ORDER BY driver_id, lap_number""", session_id,
        ):  # fmt: skip
            found.setdefault(row["driver_id"], []).append(row["relative_pct"])
        return found

    def _paired_laps(self, session_id: str, a: str, b: str) -> list[Row]:
        return self.rows(
            """SELECT a.stint_number AS stint_a, b.stint_number AS stint_b,
                100.0 * (b.lap_time_ms / a.lap_time_ms - 1) AS delta_pct
            FROM fact_pace_lap a JOIN fact_pace_lap b USING (session_id, lap_number, condition)
            WHERE session_id = ? AND a.driver_id = ? AND b.driver_id = ? AND a.exclusion IS NULL AND b.exclusion IS NULL
            ORDER BY lap_number""", session_id, a, b,
        )  # fmt: skip

    def _lap_exclusions(self, session_id: str, driver_id: str | None = None) -> list[Exclusion]:
        rows = self.rows(
            """SELECT exclusion AS reason, sum(laps)::INTEGER AS count FROM mart_lap_exclusion
            WHERE session_id = $1 AND ($2 IS NULL OR driver_id = $2) GROUP BY ALL ORDER BY 1""",
            session_id, driver_id,
        )  # fmt: skip
        return [Exclusion(**row, subject=driver_id) for row in rows]

    def _race_context(self, session_id: str) -> list[str]:
        row = self.rows(
            """SELECT count(DISTINCT lap_number) FILTER (track_status IN ('sc', 'vsc')) AS neutralised,
                count(DISTINCT lap_number) FILTER (track_status = 'red') AS red, count(DISTINCT lap_number) AS laps,
                coalesce(bool_or(compound IN ('INTERMEDIATE', 'WET')), false) AS wet,
                coalesce(bool_or(compound IN ('SOFT', 'MEDIUM', 'HARD')), false) AS dry
            FROM fact_lap WHERE session_id = ?""", session_id,
        )[0]  # fmt: skip
        notes = []
        agreement = self.rows("SELECT * FROM mart_lap_agreement WHERE session_id = ?", session_id)[0]
        if not agreement["is_confirmed"]:
            notes.append(
                f"Tours non confirmés : {agreement['confirmed_laps']} retrouvés sur {agreement['reference_laps']} chez "
                "Jolpica. Aucun rythme n'est calculé pour cette course."
            )
        if row["neutralised"]:
            notes.append(f"{row['neutralised']} tour(s) sur {row['laps']} touché(s) par une voiture de sécurité.")
        if row["red"]:
            notes.append(f"Course suspendue ({row['red']} tour(s) concerné(s)) : gommes changées sans arrêt.")
        if row["wet"]:
            notes.append("Course disputée " + ("en partie " if row["dry"] else "") + "sur pneus pluie.")
        return notes

    def _paired(self, values: Iterable[float]) -> Row | None:
        return interval(bootstrap([[value] for value in values], **self._draw()))

    def _within(self, values: list[float], pairs: list[Row]) -> Row | None:
        stints = [(pair["stint_a"], pair["stint_b"]) for pair in pairs]
        length = self._settings.pipeline["comparison"]["block_laps"]
        return interval(bootstrap(blocks(values, stints, length), **self._draw()))

    def _draw(self) -> dict[str, Any]:
        options = self._settings.pipeline["comparison"]
        return {
            "level": options["interval_level"],
            **{key: options[key] for key in ("resamples", "seed", "min_groups")},
        }

    def _interval_method(self, group: str) -> list[str]:
        options = self._settings.pipeline["comparison"]
        return [
            f"Intervalle à {options['interval_level']:.0%} par rééchantillonnage "
            f"({options['resamples']} tirages, graine "
            f"{options['seed']}) de {group}, élargi selon la loi de Student ; aucun intervalle sous "
            f"{options['min_groups']} groupes."
        ]

    def _coverage(self, seasons: list[int]) -> list[Row]:
        return self.rows(
            """SELECT s.season, s.events AS races_planned,
                (SELECT count(DISTINCT event_id) FROM fact_season_result r WHERE r.season = s.season
                    AND session_code = 'R') AS races_known,
                (SELECT count(*) FROM dim_session d JOIN mart_lap_agreement USING (session_id)
                    WHERE d.season = s.season AND is_confirmed) AS events_detailed
            FROM dim_season s WHERE list_contains(?, s.season) ORDER BY 1""", seasons,
        )  # fmt: skip

    def _incomplete(self, seasons: list[int]) -> list[str]:
        notes = []
        for row in self._coverage(seasons):
            if row["races_known"] < row["races_planned"]:
                notes.append(
                    f"Saison {row['season']} en cours : {row['races_known']} courses sur {row['races_planned']}."
                )
            if row["events_detailed"] < row["races_known"]:
                notes.append(
                    f"Saison {row['season']} : tours confirmés pour {row['events_detailed']} Grands Prix sur "
                    f"{row['races_known']}. Le rythme de course ne porte que sur ceux-là."
                )
        return notes

    def _people(self, driver_ids: Iterable[str]) -> list[Row]:
        return self.rows(
            "SELECT driver_id, given_name, family_name, code FROM dim_driver WHERE list_contains(?, "
            "driver_id) ORDER BY 1",
            list(driver_ids),
        )

    def _race(self, event_id: str) -> str:
        session_id = f"{event_id}_R"
        if not self.rows("SELECT 1 FROM dim_session WHERE session_id = ?", session_id):
            raise NoData(f"Tours et relais de {event_id} non chargés")
        return session_id

    # Sujets : identifiant interne, clé de la source ou code à trois lettres

    def driver(self, name: str) -> Row:
        rows = self.rows(
            """SELECT driver_id, given_name, family_name, code FROM dim_driver
            WHERE driver_id IN ($1, 'drv_' || lower($1)) OR code = upper($1)""", name,
        )  # fmt: skip
        return _single(rows, "pilote", name)

    def constructor(self, name: str) -> Row:
        rows = self.rows(
            "SELECT constructor_id, name FROM dim_constructor WHERE constructor_id IN ($1, 'con_' || lower($1)) "
            "OR lower(name) = lower($1)", name,
        )  # fmt: skip
        return _single(rows, "écurie", name)

    def circuit(self, name: str) -> Row:
        rows = self.rows(
            "SELECT circuit_id, name, locality, country FROM dim_circuit WHERE circuit_id IN ($1, 'cir_' || lower($1)) "
            "OR lower(locality) = lower($1)", name,
        )  # fmt: skip
        return _single(rows, "circuit", name)

    def event(self, name: str | date) -> Row:
        text = str(name)
        key = text if text.startswith("evt_") else f"evt_{text.replace('-', '')}"
        rows = self.rows("SELECT event_id, season, name, circuit_id FROM dim_event WHERE event_id = ?", key)
        return _single(rows, "Grand Prix", text)

    def _analysis(
        self,
        kind: str,
        scope: Row,
        subjects: list[Row],
        results: Row,
        warnings: list[str],
        exclusions: list[Exclusion],
        seasons: Sequence[int],
        method: list[str],
        observations: dict[str, int],
        *,
        event_ids: Sequence[str] = (),
    ) -> Analysis:
        origin = self._origin(
            self.rows(
                """
                SELECT provider, resource, max(collected_at) AS collected_at FROM (
                    SELECT provider, resource, collected_at FROM silver.season_provenance
                    WHERE list_contains($1, season)
                    UNION ALL
                    SELECT provider, resource, collected_at FROM silver.provenance
                    WHERE list_contains($2, event_id) OR list_contains($1, substr(event_id, 5, 4)::INTEGER))
                GROUP BY ALL ORDER BY ALL
                """,
                list(seasons) or [day_of(event_ids[0]).year], list(event_ids),
            )
        )  # fmt: skip
        options = self._settings.pipeline
        return Analysis(
            kind=kind,
            engine_version=__version__,
            data_updated_at=origin["data_updated_at"],
            scope={name: value for name, value in scope.items() if value is not None},
            subjects=subjects,
            parameters={**options["comparison"], **options["driving"], **options["quality"]},
            results=results,
            units=units_of(results),
            method=method,
            observations=observations,
            exclusions=[item for item in exclusions if item.count],
            warnings=warnings,
            sources=origin["provenance"].sources,
        )


def interval(found: Interval | None) -> Row | None:
    if found is None:
        return None
    return {
        "estimate": rounded(found.estimate), "low": rounded(found.low), "high": rounded(found.high),
        "excludes_zero": found.excludes_zero, "observations": found.observations, "groups": found.groups,
    }  # fmt: skip


def rounded(value: float | None, digits: int = 3) -> float | None:
    return None if value is None else round(value, digits)


def _single(rows: list[Row], what: str, name: str) -> Row:
    if len(rows) != 1:
        found = ", ".join(str(next(iter(row.values()))) for row in rows)
        raise UnknownSubject(f"{what} « {name} » " + (f"ambigu : {found}" if rows else "inconnu"))
    return rows[0]
