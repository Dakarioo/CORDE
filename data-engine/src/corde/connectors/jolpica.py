"""Connecteur Jolpica F1 (successeur d'Ergast : histoire, résultats, classements)."""

from __future__ import annotations

from typing import Any

from corde.connectors.base import ApiRequest
from corde.connectors.http import HttpClient, HttpResult, RequestRejected

PAGE_SIZE = 100  # maximum réel : une demande de 200 est ramenée à 100 sans avertissement

# ressource -> (modèle de chemin, chemin d'accès aux objets dans MRData)
RESOURCES: dict[str, tuple[str, tuple[str, str]]] = {
    "races": ("/{season}/races.json", ("RaceTable", "Races")),
    "drivers": ("/{season}/drivers.json", ("DriverTable", "Drivers")),
    "constructors": ("/{season}/constructors.json", ("ConstructorTable", "Constructors")),
    "driver_standings": ("/{season}/driverstandings.json", ("StandingsTable", "StandingsLists")),
    "constructor_standings": ("/{season}/constructorstandings.json", ("StandingsTable", "StandingsLists")),
    "season_results": ("/{season}/results.json", ("RaceTable", "Races")),
    "season_qualifying": ("/{season}/qualifying.json", ("RaceTable", "Races")),
    "season_sprints": ("/{season}/sprint.json", ("RaceTable", "Races")),
    "results": ("/{season}/{round}/results.json", ("RaceTable", "Races")),
    "qualifying": ("/{season}/{round}/qualifying.json", ("RaceTable", "Races")),
    "laps": ("/{season}/{round}/laps.json", ("RaceTable", "Races")),
    "pitstops": ("/{season}/{round}/pitstops.json", ("RaceTable", "Races")),
}
# Objets répétés à l'intérieur d'une course ou d'un classement.
NESTED = {
    "season_results": "Results",
    "season_qualifying": "QualifyingResults",
    "season_sprints": "SprintResults",
    "results": "Results",
    "qualifying": "QualifyingResults",
    "pitstops": "PitStops",
    "driver_standings": "DriverStandings",
    "constructor_standings": "ConstructorStandings",
}
# Ressources qui réunissent plusieurs courses : chaque ligne emporte la sienne. Une course peut être coupée
# entre deux pages.
ACROSS_RACES = frozenset({"season_results", "season_qualifying", "season_sprints"})


class JolpicaConnector:
    name = "jolpica"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def request(self, resource: str, **scope: Any) -> ApiRequest:
        if resource not in RESOURCES:
            raise ValueError(f"Endpoint Jolpica inconnu : {resource}")
        path = RESOURCES[resource][0].format(**scope)
        return ApiRequest(self.name, resource, path, (("limit", str(PAGE_SIZE)), ("offset", "0")))

    def send(self, request: ApiRequest) -> HttpResult:
        return self._http.get(request.path, dict(request.params))

    def records(self, resource: str, payload: Any) -> list[dict[str, Any]]:
        """Aplatit la réponse : une ligne par résultat, arrêt, tour de pilote ou entité."""
        try:
            table, collection = RESOURCES[resource][1]
            parents = payload["MRData"][table][collection]
        except (KeyError, TypeError) as error:
            raise RequestRejected(f"Réponse Jolpica inattendue pour {resource} : {str(payload)[:200]}") from error
        if resource == "laps":
            return [
                {"number": lap["number"], **timing}
                for race in parents
                for lap in race["Laps"]
                for timing in lap["Timings"]
            ]
        if resource in ACROSS_RACES:
            return [
                {"race_date": race["date"], "race_time": race.get("time"), **child}
                for race in parents
                for child in race[NESTED[resource]]
            ]
        if resource in NESTED:
            return [child for parent in parents for child in parent[NESTED[resource]]]
        return parents

    def next_page(self, request: ApiRequest, payload: Any) -> ApiRequest | None:
        data = payload["MRData"]
        following = int(data["offset"]) + int(data["limit"])
        if following >= int(data["total"]):
            return None
        return ApiRequest(
            request.provider,
            request.resource,
            request.path,
            (("limit", str(PAGE_SIZE)), ("offset", str(following))),
        )

    def announced_total(self, payload: Any) -> int | None:
        return int(payload["MRData"]["total"])
