"""F1DB vers les tables Silver de saison. Fonctions pures : aucun accès réseau ni disque.

Les tables produites sont celles que Jolpica alimente : la suite du moteur ne sait pas d'où vient une saison. Aucune
valeur n'est corrigée. Ce qui change de forme est décrit par `changes`, dans `config/sources.toml`, et publié avec les
données.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, time
from typing import Any

import polars as pl

from corde.models.f1db import Tables
from corde.transformations.identity import PREFIX, IdentityConflict, event_id
from corde.transformations.silver import Frames, Row, frame

PROVIDER = "f1db"
# Codes de F1DB vers ceux du modèle Silver. Un code inconnu arrête le chargement : le ranger au hasard fausserait les
# départs et les abandons.
OUTCOMES = {
    "DNF": "R", "NC": "N", "DSQ": "D", "EX": "E", "DNS": "W", "DNP": "W", "DNQ": "F", "DNPQ": "F",
}  # fmt: skip
PIT_LANE = "PL"
NOT_STARTED = {"DNS", "DNP", "DNQ", "DNPQ"}


class F1dbIdentity:
    """Identifiants internes des entités de F1DB.

    `config/f1db_identity.toml` énumère les entités que CORDE connaissait avant F1DB, chacune rapprochée sur preuves.
    Toute autre reçoit un identifiant tiré de sa clé F1DB, stable d'une version à l'autre.
    """

    def __init__(self, crosswalk: dict[str, dict[str, str]]) -> None:
        self._crosswalk = crosswalk

    def internal(self, entity: str, key: str) -> str:
        return self._crosswalk.get(entity, {}).get(key) or f"{PREFIX[entity]}_{key.replace('-', '_')}"

    def method(self, entity: str, key: str) -> str:
        return "crosswalk" if key in self._crosswalk.get(entity, {}) else "rule"

    def map(self, entity: str, keys: set[str]) -> dict[str, str]:
        """Deux entités de F1DB sur le même identifiant la même saison : leurs résultats se mêleraient."""
        found = {key: self.internal(entity, key) for key in sorted(keys)}
        shared = {internal for internal, count in Counter(found.values()).items() if count > 1}
        if shared:
            pairs = {key: internal for key, internal in found.items() if internal in shared}
            raise IdentityConflict(f"F1DB : plusieurs entités pour un même identifiant : {pairs}")
        return found


def known_seasons(tables: Tables, first: int) -> list[int]:
    return sorted(year for year in tables["races"]["year"].unique() if year >= first)


def race_start(day: date, at: str | None) -> datetime:
    """F1DB donne la date et l'heure en UTC. Sans heure (avant 2005), minuit UTC est retenu, comme pour Jolpica."""
    return datetime.combine(day, time.fromisoformat(at) if at else time(), tzinfo=UTC)


def build_season(season: int, tables: Tables, identity: F1dbIdentity) -> Frames:
    races = tables["races"].filter(pl.col("year") == season).sort("round")

    def of_season(name: str) -> pl.DataFrame:
        return tables[name].join(races.select(pl.col("id").alias("raceId")), on="raceId", how="semi")

    results = {"R": of_season("races-race-results"), "S": of_season("races-sprint-race-results")}
    qualifying, stops = of_season("races-qualifying-results"), of_season("races-pit-stops")
    drivers_standing, teams_standing = (
        tables[f"seasons-{entity}-standings"].filter(pl.col("year") == season) for entity in ("driver", "constructor")
    )
    teams_standing = _without_replaced_entries(teams_standing)
    drivers = identity.map("driver", _keys("driverId", *results.values(), qualifying, stops, drivers_standing))
    teams = identity.map("constructor", _keys("constructorId", *results.values(), qualifying, teams_standing))
    circuits = identity.map("circuit", _keys("circuitId", races))
    countries = {row["id"]: row for row in tables["countries"].iter_rows(named=True)}
    names = dict(tables["grands-prix"].select("id", "fullName").iter_rows())

    # Jusqu'en 2023, F1DB ne date pas les sprints : ce sont leurs résultats qui les signalent.
    sprints = set(results["S"]["raceId"]) | set(races.filter(pl.col("sprintRaceDate").is_not_null())["id"])

    events, events_by_race, xref = [], {}, []
    for race in races.iter_rows(named=True):
        start = race_start(race["date"], race["time"])
        events_by_race[race["id"]] = event = event_id(start)
        qualified = race["qualifyingDate"] and race["qualifyingTime"]
        events.append(
            {
                "event_id": event,
                "season": season,
                "round": race["round"],
                "name": names[race["grandPrixId"]],
                "circuit_id": circuits[race["circuitId"]],
                "race_start_utc": start,
                "has_sprint": race["id"] in sprints,
                "qualifying_start_utc": qualified and race_start(race["qualifyingDate"], race["qualifyingTime"]),
            }
        )
        xref.append(_link(season, "event", race["id"], event, "race_start_utc"))
    if len(set(events_by_race.values())) < races.height:
        raise IdentityConflict(f"F1DB, {season} : deux courses à la même date")
    for entity, found in (("driver", drivers), ("constructor", teams), ("circuit", circuits)):
        xref += [_link(season, entity, key, name, identity.method(entity, key)) for key, name in found.items()]

    fastest = {(race, driver): lap for race, driver, lap in of_season("races-fastest-laps").iter_rows()}

    def result(code: str, row: Row) -> Row:
        return {
            "season": season,
            "event_id": events_by_race[row["raceId"]],
            "session_code": code,
            "driver_id": drivers[row["driverId"]],
            "constructor_id": teams[row["constructorId"]],
            "position": row["positionDisplayOrder"],
            "position_text": _finish(row["positionText"]),
            "grid": 0 if row["gridPositionText"] == PIT_LANE else row["gridPositionNumber"],
            # Vide pour quelques disqualifiés : F1DB ne dit pas combien de tours ils ont faits. Zéro serait faux.
            "laps": 0 if row["laps"] is None and row["positionText"] in NOT_STARTED else row["laps"],
            "status": _status(row),
            "points": row["points"] or 0.0,
            "total_time_ms": row["timeMillis"],
            # F1DB ne donne le meilleur tour de chacun que pour la course.
            "fastest_lap_ms": fastest.get((row["raceId"], row["driverId"])) if code == "R" else None,
        }

    rows = [result(code, row) for code, table in results.items() for row in table.iter_rows(named=True)]
    # F1DB ne donne pas les victoires au classement : elles se comptent sur les courses, sprints exclus.
    winners = [row for row in rows if row["session_code"] == "R" and row["position_text"] == "1"]

    def standings(entity: str, table: pl.DataFrame, internal: dict[str, str]) -> list[Row]:
        key = f"{entity}_id"
        wins = Counter(row[key] for row in winners)
        return [
            {
                "season": season,
                key: internal[row[f"{entity}Id"]],
                "position": row["positionNumber"],
                "points": row["points"],
                "wins": wins[internal[row[f"{entity}Id"]]],
            }
            for row in table.iter_rows(named=True)
        ]

    return {
        "circuit": frame(
            "circuit",
            [
                {
                    "season": season,
                    "circuit_id": circuits[row["id"]],
                    "name": row["fullName"],
                    "locality": row["placeName"],
                    "country": countries[row["countryId"]]["name"],
                    "latitude": row["latitude"],
                    "longitude": row["longitude"],
                }
                for row in _known(tables["circuits"], circuits)
            ],
        ),
        "driver": frame(
            "driver",
            [
                {
                    "season": season,
                    "driver_id": drivers[row["id"]],
                    "given_name": row["firstName"],
                    "family_name": row["lastName"],
                    "code": row["abbreviation"],
                    "date_of_birth": row["dateOfBirth"],
                    "nationality": countries[row["nationalityCountryId"]]["demonym"],
                }
                for row in _known(tables["drivers"], drivers)
            ],
        ),
        "constructor": frame(
            "constructor",
            [
                {
                    "season": season,
                    "constructor_id": teams[row["id"]],
                    "name": row["name"],
                    "nationality": countries[row["countryId"]]["demonym"],
                }
                for row in _known(tables["constructors"], teams)
            ],
        ),
        "event": frame("event", events),
        "driver_standing": frame("driver_standing", standings("driver", drivers_standing, drivers)),
        "constructor_standing": frame("constructor_standing", standings("constructor", teams_standing, teams)),
        "season_result": frame("season_result", rows),
        "season_qualifying": frame(
            "season_qualifying",
            [
                {
                    "season": season,
                    "event_id": events_by_race[row["raceId"]],
                    "driver_id": drivers[row["driverId"]],
                    "constructor_id": teams[row["constructorId"]],
                    "position": row["positionDisplayOrder"],
                    **{f"q{phase}_ms": row[f"q{phase}Millis"] for phase in (1, 2, 3)},
                }
                for row in qualifying.iter_rows(named=True)
            ],
        ),
        "season_pit_stop": frame(
            "season_pit_stop",
            [
                {
                    "season": season,
                    "event_id": events_by_race[row["raceId"]],
                    "driver_id": drivers[row["driverId"]],
                    "stop": row["stop"],
                    "lap": row["lap"],
                    "pit_lane_ms": row["timeMillis"],
                }
                for row in stops.iter_rows(named=True)
            ],
        ),
        "xref": frame("xref", xref),
    }


def _without_replaced_entries(standing: pl.DataFrame) -> pl.DataFrame:
    """En 2018, Force India a changé de propriétaire en cours de saison : l'engagement d'origine est exclu avec 0 point
    et le nouveau classé 7e. F1DB garde les deux lignes sous la même écurie ; seule la ligne classée est retenue."""
    is_repeated = pl.len().over("constructorId") > 1
    return standing.filter(~(is_repeated & (pl.col("positionText") == "EX")))


def _keys(column: str, *tables: pl.DataFrame) -> set[str]:
    return {key for table in tables for key in table[column]}


def _known(table: pl.DataFrame, keys: dict[str, str]) -> list[Row]:
    found = table.filter(pl.col("id").is_in(list(keys))).rows(named=True)
    if missing := keys.keys() - {row["id"] for row in found}:
        raise IdentityConflict(f"F1DB : clés citées mais jamais décrites : {sorted(missing)}")
    return found


def _finish(text: str) -> str:
    if text.isdigit():
        return text
    if text not in OUTCOMES:
        raise IdentityConflict(f"F1DB : code de résultat inconnu `{text}`")
    return OUTCOMES[text]


def _status(row: Row) -> str:
    """Motif d'abandon de F1DB, sinon l'équivalent des libellés déjà utilisés par le moteur."""
    if row["reasonRetired"]:
        return row["reasonRetired"]
    if row["positionText"].isdigit():
        return "Lapped" if row["gapLaps"] else "Finished"
    return {"DSQ": "Disqualified", "DNS": "Did not start", "NC": "Not classified"}.get(row["positionText"], "Retired")


def _link(season: int, entity: str, key: Any, internal: str, method: str) -> Row:
    return {
        "season": season, "entity": entity, "provider": PROVIDER, "provider_key": str(key), "internal_id": internal,
        "method": method,
    }  # fmt: skip
