"""Lecture des messages de la direction de course : temps annulés et neutralisations."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from corde.transformations.parsing import duration_ms

DELETED = re.compile(
    r"CAR (?P<car>\d+) \(\w+\) (?:TIME (?P<time>[\d:.]+)|LAP) DELETED"
    r"(?:.*? LAP (?P<lap>\d+) (?P<clock>\d\d:\d\d:\d\d))?"
)
REINSTATED = re.compile(r"CAR (?P<car>\d+) \(\w+\) (?:TIME (?P<time>[\d:.]+)|LAP (?P<lap>\d+)) .*REINSTATED")
SEVERITY = {"green": 0, "vsc": 1, "sc": 2, "red": 3}


@dataclass
class Deletion:
    message_number: int
    car_number: int
    time_ms: int | None
    fia_lap_number: int | None
    lap_number: int | None
    method: str


@dataclass(frozen=True)
class Neutralisation:
    status: str
    start: datetime
    end: datetime | None  # None : aucun message de fin trouvé


def resolve_deletions(
    messages: list[dict[str, Any]], laps: dict[int, list[dict[str, Any]]], offset_min: int
) -> list[Deletion]:
    """Retrouve le tour OpenF1 visé par chaque annulation. Un message non compris est laissé de côté : le contrôle
    `deletions_read` le signale.

    Le numéro de tour de la FIA ne suffit pas : en qualifications il vaut celui d'OpenF1 plus un. On cherche
    donc le tour par son temps, puis par l'heure locale de l'infraction.
    """
    deletions: list[Deletion] = []
    for message in messages:
        text = message["message"] or ""
        if "REINSTATED" in text:
            found = REINSTATED.search(text)
            for item in reversed(deletions) if found else ():
                if item.car_number == int(found["car"]) and (
                    item.time_ms == duration_ms(found["time"])
                    if found["time"]
                    else item.fia_lap_number == int(found["lap"])
                ):
                    item.method = "reinstated"
                    break
        elif "DELETED" in text:
            found = DELETED.search(text)
            if not found:
                continue
            car = int(found["car"])
            lap_number, method = _locate(found, message["recorded_at"], laps.get(car, []), offset_min)
            fia_lap = int(found["lap"]) if found["lap"] else None
            time_ms = duration_ms(found["time"])
            deletions.append(Deletion(message["message_number"], car, time_ms, fia_lap, lap_number, method))
    return deletions


def _locate(
    found: re.Match[str], sent_at: datetime, laps: list[dict[str, Any]], offset_min: int
) -> tuple[int | None, str]:
    by_time = [lap["lap_number"] for lap in laps if found["time"] and lap["lap_time_ms"] == duration_ms(found["time"])]
    if len(by_time) == 1:
        return by_time[0], "time"
    if found["clock"]:
        moment = _infringement(found["clock"], sent_at, offset_min)
        started = [lap for lap in laps if lap["started_at"] and lap["started_at"] <= moment]
        if by_time:
            started = [lap for lap in started if lap["lap_number"] in by_time]
        if started:
            return max(started, key=lambda lap: lap["started_at"])["lap_number"], "clock"
    return None, "unresolved"


def _infringement(clock: str, sent_at: datetime, offset_min: int) -> datetime:
    """Heure locale de l'infraction ramenée en UTC ; elle précède toujours le message, même après minuit."""
    offset = timedelta(minutes=offset_min)
    local = sent_at + offset
    hours, minutes, seconds = map(int, clock.split(":"))
    moment = local.replace(hour=hours, minute=minutes, second=seconds, microsecond=0)
    if moment > local:
        moment -= timedelta(days=1)
    return moment - offset


def neutralisations(messages: list[dict[str, Any]]) -> list[Neutralisation]:
    """Périodes sous voiture de sécurité, réelle ou virtuelle, et sous drapeau rouge.

    Fin retenue : premier « TRACK CLEAR » ou drapeau vert après le déploiement ; pour un drapeau rouge,
    seulement la reprise de la séance, car la piste est annoncée dégagée plusieurs minutes avant.
    """
    periods: list[Neutralisation] = []
    current: tuple[str, datetime] | None = None
    for message in messages:
        started = _started(message)
        if current and _ends(current[0], message):
            periods.append(Neutralisation(current[0], current[1], message["recorded_at"]))
            current = None
        elif started and (current is None or SEVERITY[started] > SEVERITY[current[0]]):
            if current:
                periods.append(Neutralisation(current[0], current[1], message["recorded_at"]))
            current = (started, message["recorded_at"])
    if current:
        periods.append(Neutralisation(current[0], current[1], None))
    return periods


def _started(message: dict[str, Any]) -> str | None:
    text = message["message"] or ""
    if message["flag"] == "RED" or text.startswith("RED FLAG"):  # en course, la couleur n'est pas renseignée
        return "red"
    if message["category"] == "SafetyCar" and "DEPLOYED" in text:
        return "vsc" if "VSC" in text or "VIRTUAL" in text else "sc"
    return None


def _ends(status: str, message: dict[str, Any]) -> bool:
    if status == "red":
        return message["flag"] == "GREEN" or message["message"] == "SESSION STARTED"
    return message["scope"] == "Track" and message["flag"] in ("CLEAR", "GREEN")


def worst_status(start: datetime | None, end: datetime | None, periods: list[Neutralisation]) -> str:
    """Pire état de piste rencontré pendant un tour."""
    if start is None:
        return "green"
    overlapping = [
        period.status
        for period in periods
        if (end is None or period.start < end) and (period.end is None or period.end > start)
    ]
    return max(overlapping, key=SEVERITY.__getitem__, default="green")
