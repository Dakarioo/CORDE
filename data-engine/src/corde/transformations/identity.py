"""Identifiants internes et rapprochement des fournisseurs.

Trois choses changent sans prévenir et ne servent donc jamais de clé : le numéro d'un pilote (le 1 passe de
Verstappen en 2025 à Norris en 2026), le numéro de manche (décalé quand une course est annulée) et le nom d'un
Grand Prix (celui de Bahreïn s'est couru à Sepang en 2026).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Any

from corde.transformations.parsing import instant

PREFIX = {"driver": "drv", "constructor": "con", "circuit": "cir"}
MATCH_TOLERANCE = timedelta(hours=3)
# À Las Vegas, Jolpica associe parfois la date locale à l'heure UTC, soit un jour d'écart. Dates corrigées d'après les
# séances d'OpenF1, dont chaque tour est horodaté (relevé du 28/12/2026).
LOCAL_DATES = {
    "2023-11-17T08:00:00+00:00": "2023-11-18T08:00:00+00:00",  # qualifications
    "2024-11-22T06:00:00+00:00": "2024-11-23T06:00:00+00:00",  # qualifications
    "2024-11-23T06:00:00+00:00": "2024-11-24T06:00:00+00:00",  # course
}


class IdentityConflict(Exception):
    """Rapprochement impossible ou ambigu. Bloquant : attribuer des données au mauvais pilote serait pire."""


class IdentityMap:
    """Construit les identifiants internes à partir des clés Jolpica, sauf exception déclarée en configuration."""

    def __init__(self, overrides: dict[str, Any] | None = None) -> None:
        self._overrides = overrides or {}

    def internal(self, entity: str, jolpica_key: str) -> str:
        override = self._overrides.get(entity, {}).get("jolpica", {}).get(jolpica_key)
        return override or f"{PREFIX[entity]}_{jolpica_key}"

    def method(self, entity: str, jolpica_key: str) -> str:
        return "override" if jolpica_key in self._overrides.get(entity, {}).get("jolpica", {}) else "rule"


def race_start(race: dict[str, Any]) -> datetime:
    """Départ prévu. Les courses anciennes n'ont pas d'heure : minuit UTC est alors retenu."""
    if time := race.get("time"):
        announced = f"{race['date']}T{time.replace('Z', '+00:00')}"
        return instant(LOCAL_DATES.get(announced, announced))
    return datetime.fromisoformat(race["date"]).replace(tzinfo=UTC)


def qualifying_start(race: dict[str, Any]) -> datetime | None:
    planned = race.get("Qualifying") or {}
    return race_start(planned) if planned.get("time") else None


def event_id(start: datetime) -> str:
    return f"evt_{start:%Y%m%d}"


def match_race_session(start: datetime, sessions: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Séance OpenF1 correspondant à une course Jolpica, par instant de départ."""
    candidates = [
        session
        for session in sessions
        if session["session_name"] == "Race"
        and not session["is_cancelled"]
        and abs(instant(session["date_start"]) - start) <= MATCH_TOLERANCE
    ]
    if len(candidates) > 1:
        keys = [session["session_key"] for session in candidates]
        raise IdentityConflict(f"Plusieurs séances OpenF1 pour la course du {start:%Y-%m-%d} : {keys}")
    return candidates[0] if candidates else None


def match_drivers(
    openf1_drivers: list[dict[str, Any]],
    official: list[dict[str, Any]],
    session: str,
    race_results: Iterable[dict[str, Any]] = (),
) -> dict[int, dict[str, Any]]:
    """Associe chaque numéro OpenF1 de la séance à la ligne officielle Jolpica, code à trois lettres à l'appui.

    Jolpica oublie parfois un pilote dans les qualifications (STR et BEA le 12/09/2026). Les résultats de la course du
    même Grand Prix, `race_results`, suffisent alors à l'identifier ; son rang en qualifications reste inconnu.
    """
    by_number = {int(row["number"]): row for row in (*race_results, *official)}
    matched = {}
    for driver in openf1_drivers:
        number, acronym = driver["driver_number"], driver["name_acronym"]
        row = by_number.get(number)
        if row is None:
            raise IdentityConflict(f"{session} : {acronym} (n° {number}) absent des résultats officiels")
        code = row["Driver"].get("code")
        if code and code != acronym:
            raise IdentityConflict(f"{session} : le n° {number} est {acronym} chez OpenF1 et {code} chez Jolpica")
        matched[number] = row
    return matched
