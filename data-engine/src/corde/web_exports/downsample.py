"""Réduction d'un tour échantillonné, sans déplacer ni lisser aucune mesure.

Une grille régulière peut tomber entre deux mesures et effacer un freinage bref. Ici, on garde des mesures d'origine :
d'abord celles qui portent un événement, puis celles dont l'absence déformerait le plus la courbe de vitesse.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Protocol

from corde.analytics.telemetry import AlignedSample


class Measure(Protocol):
    at_ms: float
    speed_kmh: float
    throttle_pct: int | None
    brake_pct: int | None
    gear: int | None


@dataclass(frozen=True)
class Selection:
    indexes: list[int]
    critical: int
    max_speed_error_kmh: float
    gaps: list[tuple[float, float]]


def select(samples: Sequence[Measure], *, max_points: int, speed_tolerance_kmh: float, max_gap_ms: float) -> Selection:
    """Indices à garder. Les points critiques passent toujours, même au-delà de `max_points`."""
    gaps = [(a.at_ms, b.at_ms) for a, b in pairwise(samples) if b.at_ms - a.at_ms > max_gap_ms]
    kept = _critical(samples, max_gap_ms)
    critical = len(kept)
    error, worst = _worst(samples, sorted(kept))
    while worst is not None and error > speed_tolerance_kmh and len(kept) < max_points:
        kept.add(worst)
        error, worst = _worst(samples, sorted(kept))
    return Selection(sorted(kept), critical, error, gaps)


def _critical(samples: Sequence[Measure], max_gap_ms: float) -> set[int]:
    kept = {0, len(samples) - 1}
    speeds = [sample.speed_kmh for sample in samples]
    kept |= {speeds.index(max(speeds)), speeds.index(min(speeds))}
    for index in range(1, len(samples)):
        before, after = samples[index - 1], samples[index]
        # Frein et rapport sont des paliers : la première mesure du nouveau palier suffit à les reproduire.
        if before.brake_pct != after.brake_pct or before.gear != after.gear:
            kept.add(index)
        # L'accélérateur varie de façon continue : il faut les deux côtés de l'ouverture ou du lâcher.
        if _pedal(before.throttle_pct) != _pedal(after.throttle_pct) or after.at_ms - before.at_ms > max_gap_ms:
            kept |= {index - 1, index}
        # Creux et sommets de vitesse : points de corde et bouts de ligne droite.
        if index + 1 < len(samples) and (speeds[index] - speeds[index - 1]) * (speeds[index + 1] - speeds[index]) < 0:
            kept.add(index)
    return kept


def _pedal(value: int | None) -> str:
    return "unknown" if value is None else "closed" if value <= 1 else "open" if value >= 99 else "partial"


def _worst(samples: Sequence[Measure], kept: list[int]) -> tuple[float, int | None]:
    """Plus grand écart de vitesse entre une mesure écartée et la droite qui relie ses voisines gardées."""
    error, worst = 0.0, None
    for left, right in pairwise(kept):
        a, b = samples[left], samples[right]
        for index in range(left + 1, right):
            share = (samples[index].at_ms - a.at_ms) / (b.at_ms - a.at_ms)
            gap = abs(samples[index].speed_kmh - (a.speed_kmh + share * (b.speed_kmh - a.speed_kmh)))
            if gap > error:
                error, worst = gap, index
    return error, worst


def time_error(samples: Sequence[AlignedSample], kept: list[int]) -> float:
    """Plus grande erreur sur l'instant de passage à une position : ce que la réduction ajoute à un écart de temps."""
    error = 0.0
    for left, right in pairwise(kept):
        a, b = samples[left], samples[right]
        for index in range(left + 1, right):
            if b.position > a.position:
                share = (samples[index].position - a.position) / (b.position - a.position)
                error = max(error, abs(samples[index].at_ms - (a.at_ms + share * (b.at_ms - a.at_ms))))
    return error
