"""Connecteur OpenF1 (séances détaillées depuis 2023)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from corde.connectors.base import ApiRequest
from corde.connectors.http import HttpClient, HttpResult, NotFound, RequestRejected

# OpenF1 répond « No results found. » aussi bien pour un résultat vide que pour un endpoint inexistant
# (vérifié le 28/12/2026). La liste fermée évite de prendre une faute de frappe pour une absence de données.
RESOURCES = frozenset(
    {
        "meetings",
        "sessions",
        "drivers",
        "laps",
        "stints",
        "pit",
        "weather",
        "race_control",
        "session_result",
        "car_data",
        "location",
    }
)
EMPTY_DETAIL = "No results found."


class OpenF1Connector:
    name = "openf1"

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def request(self, resource: str, **scope: Any) -> ApiRequest:
        """`since` et `until` bornent la télémétrie : une séance entière dépasse la taille admise (422)."""
        if resource not in RESOURCES:
            raise ValueError(f"Endpoint OpenF1 inconnu : {resource}")
        params: list[tuple[str, str]] = []
        for key, value in scope.items():
            if key in ("since", "until"):
                if not isinstance(value, datetime) or value.tzinfo is None:
                    raise ValueError(f"{key} doit être un instant avec fuseau horaire")
                # La clé « date> » produit l'opérateur « date>= » attendu par l'API.
                params.append(("date>" if key == "since" else "date<", value.isoformat(timespec="milliseconds")))
            else:
                params.append((key, str(value)))
        return ApiRequest(self.name, resource, f"/{resource}", tuple(params))

    def send(self, request: ApiRequest) -> HttpResult:
        try:
            return self._http.get(request.path, dict(request.params))
        except NotFound as error:
            if _detail(error.body) == EMPTY_DETAIL:
                return HttpResult(error.url or request.path, 404, b"[]", {}, 1, 0)
            raise

    def records(self, resource: str, payload: Any) -> list[dict[str, Any]]:
        if not isinstance(payload, list):
            raise RequestRejected(f"Réponse OpenF1 inattendue pour {resource} : {str(payload)[:200]}")
        return payload

    def next_page(self, request: ApiRequest, payload: Any) -> ApiRequest | None:
        return None  # OpenF1 ne pagine pas : on réduit le périmètre avec des filtres.

    def announced_total(self, payload: Any) -> int | None:
        return None


def _detail(body: bytes) -> str | None:
    try:
        payload = json.loads(body)
    except ValueError:
        return None
    return payload.get("detail") if isinstance(payload, dict) else None
