"""Construction des tables Silver à partir des réponses brutes. Fonctions pures : aucun accès réseau ni disque."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, time, timedelta
from typing import Any

import polars as pl

from corde.models.silver import TABLES, Missing
from corde.transformations.identity import (
    IdentityConflict,
    IdentityMap,
    event_id,
    match_drivers,
    match_race_session,
    qualifying_start,
    race_start,
)
from corde.transformations.merged_laps import TIME_FROM_JOLPICA, separate_merged_laps
from corde.transformations.parsing import duration_ms, instant, seconds_to_ms, utc_offset_minutes
from corde.transformations.track import Neutralisation, neutralisations, resolve_deletions, worst_status

Row = dict[str, Any]
Frames = dict[str, pl.DataFrame]

SESSION_NAMES = {"Q": "Qualifying", "R": "Race"}
# OpenF1 ne publie le temps d'immobilisation qu'à partir du Grand Prix des États-Unis 2024.
STATIONARY_TIME_SINCE = datetime(2024, 10, 18, tzinfo=UTC)
LAST_DRS_SEASON = 2025
# Qualifications de Melbourne 2023 : OpenF1 applique l'heure d'hiver un jour trop tôt et annonce 6 h UTC au lieu de 5 h.
# Jolpica et les tours eux-mêmes donnent 5 h. Seul désaccord de ce genre sur 185 séances (28/12/2026).
SUMMER_TIME_MISSED = {7783: timedelta(hours=1)}


@dataclass(frozen=True)
class SessionRef:
    session_id: str
    code: str
    openf1_key: int
    starts_at: datetime
    ends_at: datetime
    utc_offset_min: int


@dataclass(frozen=True)
class EventRef:
    event_id: str
    season: int
    round: int
    name: str
    sessions: dict[str, SessionRef]


@dataclass
class SessionInputs:
    """Réponses brutes d'une séance."""

    official: list[Row]  # résultats ou qualifications Jolpica
    drivers: list[Row]
    laps: list[Row]
    stints: list[Row]
    race_control: list[Row]
    weather: list[Row]
    openf1_result: list[Row] = field(default_factory=list)
    pit: list[Row] = field(default_factory=list)
    reference_laps: list[Row] = field(default_factory=list)
    reference_pits: list[Row] = field(default_factory=list)
    race_results: list[Row] = field(default_factory=list)  # course du même Grand Prix, pour identifier un pilote


@dataclass(frozen=True)
class TelemetryWindow:
    session_id: str
    driver_id: str
    lap_number: int
    car_data: list[Row]
    location: list[Row]
    is_featured: bool = True
    is_requested: bool = False


def frame(table: str, rows: Iterable[Row]) -> pl.DataFrame:
    """Table typée ; les lignes strictement identiques sont réunies, les conflits de clé restent visibles."""
    return pl.DataFrame(list(rows), schema=TABLES[table].schema, orient="row", strict=True).unique(maintain_order=True)


# --- Saison -----------------------------------------------------------------------------------------


def build_season(season: int, raw: dict[str, list[Row]], identity: IdentityMap) -> Frames:
    circuits: dict[str, Row] = {}
    events, xref = [], []

    def link(entity: str, provider: str, key: Any, internal: str, method: str) -> None:
        xref.append(
            {
                "season": season, "entity": entity, "provider": provider, "provider_key": str(key),
                "internal_id": internal, "method": method,
            }
        )  # fmt: skip

    for race in raw["races"]:
        circuit = race["Circuit"]
        circuit_id = identity.internal("circuit", circuit["circuitId"])
        circuits[circuit_id] = {
            "season": season,
            "circuit_id": circuit_id,
            "name": circuit["circuitName"],
            "locality": circuit["Location"]["locality"],
            "country": circuit["Location"]["country"],
            "latitude": float(circuit["Location"]["lat"]),
            "longitude": float(circuit["Location"]["long"]),
        }
        start = race_start(race)
        event = event_id(start)
        events.append(
            {
                "event_id": event,
                "season": season,
                "round": int(race["round"]),
                "name": race["raceName"],
                "circuit_id": circuit_id,
                "race_start_utc": start,
                "has_sprint": "Sprint" in race,
                "qualifying_start_utc": qualifying_start(race),
            }
        )
        method = identity.method("circuit", circuit["circuitId"])
        link("circuit", "jolpica", circuit["circuitId"], circuit_id, method)
        link("event", "jolpica", f"{season}/{race['round']}", event, "race_start_utc")
        if session := match_race_session(start, raw["openf1_sessions"]):
            link("event", "openf1", session["meeting_key"], event, "race_start_utc")
            link("circuit", "openf1", session["circuit_key"], circuit_id, "via_event")

    drivers, constructors = [], []
    for driver in raw["drivers"]:
        driver_id = identity.internal("driver", driver["driverId"])
        link("driver", "jolpica", driver["driverId"], driver_id, identity.method("driver", driver["driverId"]))
        born = driver.get("dateOfBirth")
        drivers.append(
            {
                "season": season,
                "driver_id": driver_id,
                "given_name": driver["givenName"],
                "family_name": driver["familyName"],
                "code": driver.get("code"),
                "date_of_birth": datetime.fromisoformat(born).date() if born else None,
                "nationality": driver.get("nationality"),
            }
        )
    for item in raw["constructors"]:
        constructor_id = identity.internal("constructor", item["constructorId"])
        method = identity.method("constructor", item["constructorId"])
        link("constructor", "jolpica", item["constructorId"], constructor_id, method)
        constructors.append(
            {
                "season": season,
                "constructor_id": constructor_id,
                "name": item["name"],
                "nationality": item.get("nationality"),
            }
        )

    def standing(row: Row, entity: str, key: str) -> Row:
        return {
            "season": season,
            f"{entity}_id": identity.internal(entity, key),
            "position": int(row["position"]) if row.get("position") else None,
            "points": float(row["points"]),
            "wins": int(row["wins"]),
        }

    return {
        "circuit": frame("circuit", circuits.values()),
        "driver": frame("driver", drivers),
        "constructor": frame("constructor", constructors),
        "event": frame("event", events),
        "driver_standing": frame(
            "driver_standing",
            [standing(row, "driver", row["Driver"]["driverId"]) for row in raw["driver_standings"]],
        ),
        "constructor_standing": frame(
            "constructor_standing",
            [standing(row, "constructor", row["Constructor"]["constructorId"]) for row in raw["constructor_standings"]],
        ),
        "season_result": frame(
            "season_result",
            [
                {"season": season, "session_code": code, **_result(row, identity)}
                for code, resource in (("R", "season_results"), ("S", "season_sprints"))
                for row in raw[resource]
            ],
        ),
        "season_qualifying": frame(
            "season_qualifying",
            [
                {
                    "season": season,
                    "event_id": _event_of(row),
                    "driver_id": identity.internal("driver", row["Driver"]["driverId"]),
                    "constructor_id": identity.internal("constructor", row["Constructor"]["constructorId"]),
                    "position": int(row["position"]),
                    **{f"q{phase}_ms": duration_ms(row.get(f"Q{phase}")) for phase in (1, 2, 3)},
                }
                for row in raw["season_qualifying"]
            ],
        ),
        "xref": frame("xref", xref),
    }


def _event_of(row: Row) -> str:
    return event_id(race_start({"date": row["race_date"], "time": row["race_time"]}))


def _finish(row: Row) -> str:
    """Rang officiel ou lettre. Jolpica laisse parfois son rang à un disqualifié (Belgique 2024) : le statut prime."""
    return "D" if row["status"] == "Disqualified" else row["positionText"]


def _result(row: Row, identity: IdentityMap) -> Row:
    total = (row.get("Time") or {}).get("millis")
    return {
        "event_id": _event_of(row),
        "driver_id": identity.internal("driver", row["Driver"]["driverId"]),
        "constructor_id": identity.internal("constructor", row["Constructor"]["constructorId"]),
        "position": int(row["position"]),
        "position_text": _finish(row),
        "grid": int(row["grid"]),
        "laps": int(row["laps"]),
        "status": row["status"],
        "points": float(row["points"]),
        "total_time_ms": int(total) if total else None,
        "fastest_lap_ms": duration_ms(((row.get("FastestLap") or {}).get("Time") or {}).get("time")),
    }


def locate_event(race: Row, openf1_sessions: list[Row], codes: Iterable[str]) -> EventRef:
    """Relie une course Jolpica aux séances OpenF1 du même week-end."""
    start = race_start(race)
    main = match_race_session(start, openf1_sessions)
    if main is None:
        raise IdentityConflict(f"Aucune séance OpenF1 pour {race['raceName']} ({start:%Y-%m-%d})")
    event = event_id(start)
    sessions = {}
    for code in codes:
        found = [
            row
            for row in openf1_sessions
            if row["meeting_key"] == main["meeting_key"] and row["session_name"] == SESSION_NAMES[code]
        ]
        if len(found) != 1:
            raise IdentityConflict(f"{event} : {len(found)} séance(s) OpenF1 pour {SESSION_NAMES[code]}")
        row = found[0]
        late = SUMMER_TIME_MISSED.get(row["session_key"], timedelta(0))
        sessions[code] = SessionRef(
            session_id=f"{event}_{code}",
            code=code,
            openf1_key=row["session_key"],
            starts_at=instant(row["date_start"]) - late,
            ends_at=instant(row["date_end"]) - late,
            utc_offset_min=utc_offset_minutes(row["gmt_offset"]) + late // timedelta(minutes=1),
        )
    return EventRef(event, int(race["season"]), int(race["round"]), race["raceName"], sessions)


# --- Grand Prix -------------------------------------------------------------------------------------


class EventBuilder:
    """Assemble les tables d'un Grand Prix et consigne le motif de chaque valeur vide."""

    def __init__(self, event: EventRef, identity: IdentityMap) -> None:
        self.event = event
        self.identity = identity
        self.rows: dict[str, list[Row]] = defaultdict(list)

    # Valeurs vides

    def _explain(
        self, table: str, key: Iterable[Any], column: str, reason: Missing, rule: str, raw: Any = None
    ) -> None:
        self.rows["missing_value"].append(
            {
                "event_id": self.event.event_id,
                "table_name": table,
                "record_key": "|".join(str(part) for part in key),
                "column_name": column,
                "reason": reason.value,
                "rule": rule,
                "raw_value": None if raw is None else str(raw),
            }
        )

    def _add(self, table: str, row: Row, motives: dict[str, tuple[Missing, str]] | None = None) -> None:
        """Ajoute une ligne. Une mesure hors de son domaine est retirée ; un vide sans motif reste `absent`."""
        definition = TABLES[table]
        key = [_key_text(row[name]) for name in definition.key]
        for name, column in definition.columns.items():
            if not column.explain_nulls:
                continue
            value = row[name]
            if value is not None and column.bounds and not column.bounds[0] <= value <= column.bounds[1]:
                self._explain(table, key, name, Missing.INVALID, "hors_domaine", value)
                row[name] = None
            elif value is None:
                reason, rule = (motives or {}).get(name, (Missing.ABSENT, "vide_chez_le_fournisseur"))
                if rule != "colonne_entiere":
                    self._explain(table, key, name, reason, rule)
        self.rows[table].append(row)

    def _reject(self, table: str, key: Iterable[Any], reason: str, raw: Row, occurrences: int = 1) -> None:
        """Rien n'est écarté en silence : l'enregistrement d'origine reste lisible à côté des données."""
        self.rows["rejected_record"].append(
            {
                "event_id": self.event.event_id,
                "table_name": table,
                "record_key": "|".join(_key_text(part) for part in key),
                "reason": reason,
                "occurrences": occurrences,
                "raw_value": json.dumps(raw, ensure_ascii=False, sort_keys=True, default=str),
            }
        )

    # Séances

    def add_session(self, session: SessionRef, inputs: SessionInputs) -> None:
        matched = match_drivers(inputs.drivers, inputs.official, session.session_id, inputs.race_results)
        ids = {number: self.identity.internal("driver", row["Driver"]["driverId"]) for number, row in matched.items()}
        self.rows["session"].append(
            {
                "session_id": session.session_id,
                "event_id": self.event.event_id,
                "season": self.event.season,
                "code": session.code,
                "openf1_session_key": session.openf1_key,
                "starts_at": session.starts_at,
                "ends_at": session.ends_at,
                "utc_offset_min": session.utc_offset_min,
            }
        )
        for driver in inputs.drivers:
            number = driver["driver_number"]
            self.rows["entry"].append(
                {
                    "session_id": session.session_id,
                    "driver_id": ids[number],
                    "constructor_id": self._constructor(matched[number]),
                    "car_number": number,
                    "code": driver["name_acronym"],
                    "team_colour": driver["team_colour"],
                }
            )
        if session.code == "R":
            for row in inputs.official:
                self._race_result(session, row)
        else:
            for row in inputs.official:
                self._qualifying_result(session, row)
        if not inputs.pit:
            stops = self._stops_from_reference(session, inputs.reference_pits, ids)
            inputs = replace(inputs, pit=stops, reference_pits=[])
        messages = self._race_control(session, inputs.race_control)
        self._weather(session, inputs.weather)
        stints = self._stints(session, inputs.stints, ids)
        self._pit_stops(session, inputs.pit, inputs.reference_pits, ids, neutralisations(messages))
        self._laps(session, inputs, ids, messages, stints)
        for row in inputs.reference_laps:
            self.rows["lap_reference"].append(
                {
                    "session_id": session.session_id,
                    "driver_id": self.identity.internal("driver", row["driverId"]),
                    "lap_number": int(row["number"]),
                    "lap_time_ms": duration_ms(row["time"]),
                    "position": int(row["position"]),
                }
            )

        for row in inputs.openf1_result:
            race = session.code == "R"
            self.rows["result_reference"].append(
                {
                    "session_id": session.session_id,
                    "driver_id": ids[row["driver_number"]],
                    "position": row["position"] if isinstance(row["position"], int) else None,
                    "laps": row["number_of_laps"],
                    "points": row.get("points") if race else None,
                    "total_time_ms": seconds_to_ms(row.get("duration")) if race else None,
                    "outcome": next((name for name in ("dsq", "dns", "dnf") if row[name]), None),
                }
            )

    def _constructor(self, official: Row) -> str:
        return self.identity.internal("constructor", official["Constructor"]["constructorId"])

    def _race_result(self, session: SessionRef, row: Row) -> None:
        fastest, laps = row.get("FastestLap") or {}, int(row["laps"])
        total = (row.get("Time") or {}).get("millis")
        retired = not _finish(row).isdigit()
        motives = {}
        if retired:
            motives["total_time_ms"] = (Missing.NOT_APPLICABLE, "pilote_non_classe")
        if laps == 0:
            # Jolpica annonce aussi 0 tour pour certains disqualifiés arrivés au bout (Chine 2025).
            reason = (Missing.NOT_APPLICABLE, "aucun_tour_termine")
            if _finish(row) == "D":
                reason = (Missing.NOT_PROVIDED, "disqualifie_sans_detail")
            motives["fastest_lap_number"] = motives["fastest_lap_ms"] = reason
        self._add(
            "race_result",
            {
                "session_id": session.session_id,
                "driver_id": self.identity.internal("driver", row["Driver"]["driverId"]),
                "constructor_id": self._constructor(row),
                "position": int(row["position"]),
                "position_text": _finish(row),
                "grid": int(row["grid"]),
                "laps": laps,
                "status": row["status"],
                "points": float(row["points"]),
                "total_time_ms": int(total) if total else None,
                "fastest_lap_number": int(fastest["lap"]) if fastest.get("lap") else None,
                "fastest_lap_ms": duration_ms((fastest.get("Time") or {}).get("time")),
            },
            motives,
        )

    def _qualifying_result(self, session: SessionRef, row: Row) -> None:
        # Jolpica omet la clé quand le pilote n'a pas atteint la phase et la laisse vide s'il n'y a pas fait de temps.
        motives = {
            f"q{phase}_ms": (Missing.NOT_APPLICABLE, "phase_non_atteinte") for phase in (2, 3) if f"Q{phase}" not in row
        }
        self._add(
            "qualifying_result",
            {
                "session_id": session.session_id,
                "driver_id": self.identity.internal("driver", row["Driver"]["driverId"]),
                "constructor_id": self._constructor(row),
                "position": int(row["position"]),
                **{f"q{phase}_ms": duration_ms(row.get(f"Q{phase}")) for phase in (1, 2, 3)},
            },
            motives,
        )

    def _race_control(self, session: SessionRef, raw: list[Row]) -> list[Row]:
        ordered = sorted(raw, key=lambda row: instant(row["date"]))  # tri stable : l'ordre d'origine départage
        messages = [
            {
                "session_id": session.session_id,
                "message_number": number,
                "recorded_at": instant(row["date"]),
                **{name: row[name] for name in ("category", "flag", "scope", "lap_number", "message")},
            }
            for number, row in enumerate(ordered, start=1)
        ]
        self.rows["race_control"] += messages
        self._phases = _phase_starts(ordered) if session.code == "Q" else []
        return messages

    def _weather(self, session: SessionRef, raw: list[Row]) -> None:
        for row in raw:
            self.rows["weather"].append(
                {
                    "session_id": session.session_id,
                    "recorded_at": instant(row["date"]),
                    "air_temperature_c": row["air_temperature"],
                    "track_temperature_c": row["track_temperature"],
                    "humidity_pct": row["humidity"],
                    "pressure_mbar": row["pressure"],
                    "wind_speed_ms": row["wind_speed"],
                    "wind_direction_deg": row["wind_direction"],
                    "is_raining": None if row["rainfall"] is None else row["rainfall"] > 0,
                }
            )

    def _stints(self, session: SessionRef, raw: list[Row], ids: dict[int, str]) -> dict[int, list[Row]]:
        by_car = defaultdict(list)
        for row in raw:
            if row["driver_number"] not in ids:
                # Numéro absent de la séance, donc sans tour : douze le 29/06/2025 aux qualifications.
                key = (session.session_id, row["driver_number"], row["stint_number"])
                self._reject("stint", key, "unknown_car", row)
                continue
            if row["lap_start"] is None or row["lap_end"] is None:
                # Relais annoncé mais jamais commencé.
                key = (session.session_id, ids[row["driver_number"]], row["stint_number"])
                self._reject("stint", key, "never_started", row)
                continue
            stint = {
                "session_id": session.session_id,
                "driver_id": ids[row["driver_number"]],
                "stint_number": row["stint_number"],
                "compound": row["compound"],
                "first_lap": row["lap_start"],
                "last_lap": row["lap_end"],
                "tyre_age_at_start_laps": row["tyre_age_at_start"],
            }
            by_car[row["driver_number"]].append(stint)
            self.rows["stint"].append(stint)
        return by_car

    def _stops_from_reference(self, session: SessionRef, reference: list[Row], ids: dict[int, str]) -> list[Row]:
        """Arrêts de Jolpica au format d'OpenF1, qui n'en publie aucun avant juin 2023.

        Jolpica donne l'heure locale d'entrée dans la voie des stands, OpenF1 l'instant de sortie : une fois la durée
        ajoutée, 1,1 s d'écart en médiane sur 3 184 arrêts communs. L'immobilisation reste inconnue.
        """
        numbers = {driver_id: number for number, driver_id in ids.items()}
        offset = timedelta(minutes=session.utc_offset_min)
        day = (session.starts_at + offset).date()
        stops = []
        for row in reference:
            lane_ms = duration_ms(row.get("duration"))
            entry = datetime.combine(day, time.fromisoformat(row["time"]), UTC) - offset
            stops.append(
                {
                    "driver_number": numbers[self.identity.internal("driver", row["driverId"])],
                    "lap_number": int(row["lap"]),
                    "date": (entry + timedelta(milliseconds=lane_ms or 0)).isoformat(),
                    "lane_duration": lane_ms and lane_ms / 1000,
                    "stop_duration": None,
                    "source": "jolpica",
                }
            )
        return stops

    def _pit_stops(
        self,
        session: SessionRef,
        raw: list[Row],
        reference: list[Row],
        ids: dict[int, str],
        periods: list[Neutralisation],
    ) -> None:
        known = {
            (self.identity.internal("driver", row["driverId"]), int(row["lap"])): duration_ms(row.get("duration"))
            for row in reference
        }
        for row in raw:
            driver_id, moment = ids[row["driver_number"]], instant(row["date"])
            if moment < session.starts_at:
                self._reject("pit_stop", (session.session_id, driver_id, row["lap_number"]), "before_start", row)
                continue
            # Milieu du passage : une voiture sortie une seconde après le drapeau rouge s'est vraiment arrêtée.
            middle = moment - timedelta(seconds=(row["lane_duration"] or 0) / 2)
            motives = {}
            if moment < STATIONARY_TIME_SINCE:
                motives["stationary_ms"] = (Missing.NOT_PROVIDED, "openf1_avant_octobre_2024")
            self._add(
                "pit_stop",
                {
                    "session_id": session.session_id,
                    "driver_id": driver_id,
                    "lap_number": row["lap_number"],
                    "recorded_at": moment,
                    "pit_lane_ms": seconds_to_ms(row["lane_duration"]),
                    "stationary_ms": seconds_to_ms(row["stop_duration"]),
                    "reference_pit_lane_ms": known.get((driver_id, row["lap_number"])),
                    "track_status": worst_status(middle, middle, periods),
                    "source": row.get("source", "openf1"),
                },
                motives,
            )

    def _laps(
        self,
        session: SessionRef,
        inputs: SessionInputs,
        ids: dict[int, str],
        messages: list[Row],
        stints: dict[int, list[Row]],
    ) -> None:
        received: dict[int, list[Row]] = defaultdict(list)
        for raw in sorted(inputs.laps, key=lambda row: (row["driver_number"], row["lap_number"])):
            received[raw["driver_number"]].append(raw)
        reference: dict[str, dict[int, int]] = defaultdict(dict)
        for row in inputs.reference_laps:
            driver_id = self.identity.internal("driver", row["driverId"])
            reference[driver_id][int(row["number"])] = duration_ms(row["time"])
        by_car = {
            car: [
                {
                    "raw": raw,
                    "lap_number": raw["lap_number"],
                    "started_at": instant(raw["date_start"]) if raw["date_start"] else None,
                    "lap_time_ms": seconds_to_ms(raw["lap_duration"]),
                }
                for raw in separate_merged_laps(rows, reference[ids[car]])
            ]
            for car, rows in received.items()
        }
        deletions = resolve_deletions(messages, by_car, session.utc_offset_min)
        for item in deletions:
            if item.car_number not in ids:
                raise IdentityConflict(f"{session.session_id} : temps annulé pour le n° {item.car_number}, inconnu")
            self.rows["deleted_lap"].append(
                {
                    "session_id": session.session_id,
                    "message_number": item.message_number,
                    "driver_id": ids[item.car_number],
                    "fia_lap_number": item.fia_lap_number,
                    "lap_number": item.lap_number,
                    "method": item.method,
                }
            )
        deleted = {(item.car_number, item.lap_number) for item in deletions if item.method in ("time", "clock")}
        pit_laps = {(row["driver_number"], row["lap_number"]) for row in inputs.pit}
        periods = neutralisations(messages)
        for car, laps in by_car.items():
            for index, lap in enumerate(laps):
                following = laps[index + 1] if index + 1 < len(laps) else None
                in_lap = (car, lap["lap_number"]) in pit_laps or bool(following and following["raw"]["is_pit_out_lap"])
                stint = _stint_of(stints.get(car, []), lap["lap_number"])
                self._lap(
                    session, ids[car], lap, following, in_lap, (car, lap["lap_number"]) in deleted, stint, periods
                )

    def _lap(
        self,
        session: SessionRef,
        driver_id: str,
        lap: Row,
        following: Row | None,
        in_lap: bool,
        deleted: bool,
        stint: Row | None,
        periods: list[Neutralisation],
    ) -> None:
        raw, start = lap["raw"], lap["started_at"]
        unfinished = raw["lap_duration"] is None and raw["duration_sector_3"] is None
        end = following["started_at"] if following else None
        if start and lap["lap_time_ms"] is not None:
            end = start + timedelta(milliseconds=lap["lap_time_ms"])
        row = {
            "session_id": session.session_id,
            "driver_id": driver_id,
            "lap_number": lap["lap_number"],
            "started_at": start,
            "lap_time_ms": lap["lap_time_ms"],
            "sector1_ms": seconds_to_ms(raw["duration_sector_1"]),
            "sector2_ms": seconds_to_ms(raw["duration_sector_2"]),
            "sector3_ms": seconds_to_ms(raw["duration_sector_3"]),
            "speed_i1_kmh": raw["i1_speed"],
            "speed_i2_kmh": raw["i2_speed"],
            "speed_trap_kmh": raw["st_speed"],
            "is_out_lap": raw["is_pit_out_lap"],
            "is_in_lap": in_lap,
            "is_deleted": deleted,
            "track_status": worst_status(start, end, periods),
            "qualifying_phase": _phase_at(self._phases, start),
            "compound": stint["compound"] if stint else None,
            "tyre_age_laps": _tyre_age(stint, lap["lap_number"]),
            "stint_number": stint["stint_number"] if stint else None,
            "correction": raw["correction"],
        }
        timed = ("lap_time_ms", "sector1_ms", "sector2_ms", "sector3_ms")
        speeds = ("speed_i1_kmh", "speed_i2_kmh", "speed_trap_kmh")
        motives: dict[str, tuple[Missing, str]] = {}
        if unfinished:
            motives = dict.fromkeys(timed + speeds, (Missing.NOT_APPLICABLE, "tour_non_termine"))
        if raw["is_pit_out_lap"]:
            # Le chronométrage part de la ligne : un tour commencé aux stands n'a ni secteur 1 ni temps complet.
            motives |= dict.fromkeys(("lap_time_ms", "sector1_ms"), (Missing.NOT_APPLICABLE, "depart_des_stands"))
        if raw["correction"] == TIME_FROM_JOLPICA:
            motives |= dict.fromkeys(timed + speeds, (Missing.ABSENT, "tours_confondus_par_openf1"))
        self._add("lap", row, motives)

    # Télémétrie

    def add_telemetry(self, window: TelemetryWindow) -> None:
        base = {"session_id": window.session_id, "driver_id": window.driver_id, "lap_number": window.lap_number}
        without_drs = self.event.season > LAST_DRS_SEASON and all(row["drs"] is None for row in window.car_data)
        motives = {"drs_code": (Missing.NOT_APPLICABLE, "colonne_entiere")} if without_drs else {}
        if without_drs and not any(row["column_name"] == "drs_code" for row in self.rows["missing_value"]):
            self._explain("telemetry_car", "*", "drs_code", Missing.NOT_APPLICABLE, "drs_supprime_en_2026")
        for row in window.car_data:
            self._add(
                "telemetry_car",
                base
                | {
                    "recorded_at": instant(row["date"]),
                    "speed_kmh": row["speed"],
                    "engine_rpm": row["rpm"],
                    "gear": row["n_gear"],
                    "throttle_pct": row["throttle"],
                    "brake_pct": row["brake"],
                    "drs_code": row["drs"],
                },
                motives,
            )
        for row in window.location:
            recorded_at = instant(row["date"])
            if None in (row["x"], row["y"], row["z"]):
                key = (window.session_id, window.driver_id, window.lap_number, recorded_at)
                self._reject("telemetry_position", key, "incomplete", row)
                continue
            position = {"recorded_at": recorded_at, "x": row["x"], "y": row["y"], "z": row["z"]}
            self.rows["telemetry_position"].append(base | position)
        self.rows["telemetry_lap"].append(
            base | {"is_featured": window.is_featured, "is_requested": window.is_requested}
        )

    def frames(self) -> Frames:
        """Tables terminées. Les lignes strictement identiques sont réunies et consignées comme rejetées."""
        names = [name for name, table in TABLES.items() if table.scope == "event" and name != "rejected_record"]
        frames = {name: frame(name, self.rows[name]) for name in names}
        for name in names:
            if frames[name].height == len(self.rows[name]) or name == "missing_value":
                continue  # un doublon écarté emporte ses motifs de vide : inutile de les compter aussi
            texts = (json.dumps(row, sort_keys=True, default=_key_text) for row in self.rows[name])
            for text, count in Counter(texts).items():
                if count > 1:
                    row = json.loads(text)
                    key = [row[part] for part in TABLES[name].key]
                    self._reject(name, key, "identical_duplicate", row, count - 1)
        return frames | {"rejected_record": frame("rejected_record", self.rows["rejected_record"])}


def _key_text(value: Any) -> str:
    return value.isoformat() if isinstance(value, datetime) else str(value)


def _phase_starts(messages: list[Row]) -> list[tuple[datetime, int]]:
    """Départs de phase et reprises après interruption, dans l'ordre.

    En 2026, OpenF1 n'indique pas toujours la phase pendant Q1 (Suzuka, Miami, Montréal). Un départ sans phase reprend
    la précédente ; s'il n'y en a pas, il appartient à celle qui précède la première phase annoncée.
    """
    starts = [row for row in messages if row["category"] == "SessionStatus" and row["message"] == "SESSION STARTED"]
    announced = [row["qualifying_phase"] for row in starts if row["qualifying_phase"]]
    if not announced:
        return []
    phase = announced[0] if starts[0]["qualifying_phase"] else max(announced[0] - 1, 1)
    found = []
    for row in starts:
        phase = row["qualifying_phase"] or phase
        found.append((instant(row["date"]), phase))
    return found


def _phase_at(phases: list[tuple[datetime, int]], start: datetime | None) -> int | None:
    """Phase de qualifications en cours au début du tour. Un tour sans horodatage appartient à la première."""
    if not phases:
        return None
    if start is None:
        return phases[0][1]
    # Une seconde de marge : les voitures attendent en bout de voie des stands à l'ouverture de la phase.
    started = [phase for moment, phase in phases if moment <= start + timedelta(seconds=1)]
    return started[-1] if started else phases[0][1]


def _stint_of(stints: list[Row], lap_number: int) -> Row | None:
    return next((stint for stint in stints if stint["first_lap"] <= lap_number <= stint["last_lap"]), None)


def _tyre_age(stint: Row | None, lap_number: int) -> int | None:
    if stint is None or stint["tyre_age_at_start_laps"] is None:
        return None
    return stint["tyre_age_at_start_laps"] + lap_number - stint["first_lap"]
