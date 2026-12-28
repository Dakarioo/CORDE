"""Conversion des formats de temps des fournisseurs. Toutes les durées deviennent des millisecondes entières."""

from __future__ import annotations

from datetime import UTC, datetime


def duration_ms(text: str | None) -> int | None:
    """`21.464`, `1:24.544` ou `1:27:36.635` en millisecondes ; vide ou absent donne None."""
    if not text:
        return None
    total = 0
    *larger, seconds = text.split(":")
    for part in larger:
        total = total * 60 + int(part)
    whole, _, fraction = seconds.partition(".")
    return (total * 60 + int(whole)) * 1000 + int(fraction[:3].ljust(3, "0"))


def seconds_to_ms(value: float | None) -> int | None:
    return None if value is None else round(value * 1000)


def utc_offset_minutes(text: str) -> int:
    """`04:00:00` ou `-05:00:00` en minutes."""
    sign = -1 if text.startswith("-") else 1
    hours, minutes, _ = text.lstrip("+-").split(":")
    return sign * (int(hours) * 60 + int(minutes))


def instant(text: str) -> datetime:
    """Instant ISO 8601 en UTC. Un horodatage sans fuseau est refusé plutôt que supposé."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        raise ValueError(f"Horodatage sans fuseau horaire : {text}")
    return moment.astimezone(UTC)
