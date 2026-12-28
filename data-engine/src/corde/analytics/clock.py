"""Horloge de chaque tour, vérifiée par les coordonnées de la voiture.

OpenF1 annonce un départ de tour approximatif : le plus souvent à 0,1 s près, parfois à 1 s, soit 70 m sur la piste.
Les mesures d'un tour décalé tombent alors au mauvais endroit. Or toutes les voitures franchissent les mêmes lignes
(départ, fins de secteur, arrivée) à des instants chronométrés. Les coordonnées à ces instants devraient donc être
les mêmes pour tous les tours : le retard qui les y ramène est l'erreur d'horloge.

Le résultat est relatif : une erreur commune à tous les tours reste invisible et n'a aucun effet sur une comparaison.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import accumulate, pairwise
from math import hypot
from statistics import median

from corde.analytics.telemetry import SampledLap, interpolate

ROUNDS = 4  # le consensus se déplace un peu à chaque passe ; il est stable bien avant
HEADING_MS = 150.0
# OpenF1 ne documente pas l'unité des coordonnées. C'est le décimètre : la longueur du tracé vaut 9,95 fois la distance
# obtenue en intégrant la vitesse. Au-delà de 50 m de côté, la voiture n'est pas sur la même portion de piste.
MAX_ASIDE = 500.0


@dataclass(frozen=True)
class Track:
    """Positions d'une voiture pendant un tour. Instants en ms depuis le départ annoncé, coordonnées en décimètres."""

    times: list[float]
    xs: list[float]
    ys: list[float]

    def covers(self, moment: float) -> bool:
        return len(self.times) > 1 and self.times[0] <= moment <= self.times[-1]

    def at(self, moment: float) -> tuple[float, float]:
        return interpolate(self.times, self.xs, moment), interpolate(self.times, self.ys, moment)

    def velocity(self, moment: float) -> tuple[float, float]:
        """Déplacement en décimètres par milliseconde autour d'un instant."""
        before, after = max(moment - HEADING_MS, self.times[0]), min(moment + HEADING_MS, self.times[-1])
        (x0, y0), (x1, y1) = self.at(before), self.at(after)
        return (x1 - x0) / (after - before), (y1 - y0) / (after - before)

    def path(self) -> tuple[list[float], list[float]]:
        """Instants et distance cumulée en mètres."""
        steps = (
            hypot(x1 - x0, y1 - y0) / 10
            for (x0, x1), (y0, y1) in zip(pairwise(self.xs), pairwise(self.ys), strict=True)
        )
        return self.times, [0.0, *accumulate(steps)]

    def shifted(self, offset_ms: float) -> Track:
        return replace(self, times=[moment - offset_ms for moment in self.times])


@dataclass(frozen=True)
class ClockOffset:
    offset_ms: float  # à retrancher des instants de mesure ; positif : les mesures sont en retard sur le chronométrage
    spread_ms: float  # désaccord médian entre les lignes après correction : précision de l'estimation
    lines: int  # lignes utilisées


def clock_offsets(
    laps: Sequence[tuple[SampledLap, Track]], min_laps: int, *, without: int | None = None
) -> list[ClockOffset | None]:
    """Décalage de chaque tour par rapport au consensus des autres ; vide si trop peu de tours pour en former un.

    `without` ignore une ligne (0 : départ, 3 : arrivée), pour mesurer ensuite l'erreur commise à cet endroit.
    """
    lines = [(0.0, *map(float, lap.sector_ends_ms), float(lap.lap_time_ms)) for lap, _ in laps]
    usable = [index for index, (_, track) in enumerate(laps) if len(lines[index]) == 4 and len(track.times) > 1]
    if len(usable) < min_laps:
        return [None] * len(laps)
    offsets = dict.fromkeys(usable, 0.0)
    errors: dict[int, list[float]] = {}
    for _ in range(ROUNDS):
        errors = {index: [] for index in usable}
        for line in range(4):
            if line == without:
                continue
            moments = {index: lines[index][line] + offsets[index] for index in usable}
            places = {index: laps[index][1].at(at) for index, at in moments.items() if laps[index][1].covers(at)}
            if len(places) < min_laps:
                continue
            centre = median(x for x, _ in places.values()), median(y for _, y in places.values())
            for index, (x, y) in places.items():
                late = _delay(x - centre[0], y - centre[1], laps[index][1].velocity(moments[index]))
                if late is not None:
                    errors[index].append(late)
        for index, found in errors.items():
            if found:
                offsets[index] -= median(found)
    results: list[ClockOffset | None] = [None] * len(laps)
    for index, found in errors.items():
        if len(found) >= 2:  # une seule ligne ne permet aucune vérification
            centre_ms = median(found)
            spread = median(abs(value - centre_ms) for value in found)
            results[index] = ClockOffset(offsets[index], spread, len(found))
    return results


def _delay(dx: float, dy: float, velocity: tuple[float, float]) -> float | None:
    """Avance en ms d'une voiture située à (dx, dy) de la ligne ; vide si elle n'est pas sur la même portion."""
    vx, vy = velocity
    speed = hypot(vx, vy)
    if not speed or abs(dx * vy - dy * vx) / speed > MAX_ASIDE:
        return None
    return (dx * vx + dy * vy) / speed**2


def shift(lap: SampledLap, offset_ms: float) -> SampledLap:
    """Tour dont les mesures sont replacées dans le temps du chronométrage."""
    path = lap.path and ([moment - offset_ms for moment in lap.path[0]], lap.path[1])
    return replace(lap, samples=[replace(sample, at_ms=sample.at_ms - offset_ms) for sample in lap.samples], path=path)


def coordinate_delta(
    reference: Track, other: Track, moments: Sequence[float], *, search_ms: float = 6000.0
) -> list[float | None]:
    """Écart de temps obtenu par les seules coordonnées, à chaque instant du tour de référence.

    Quand l'autre voiture franchit-elle la ligne perpendiculaire à la trajectoire de la référence ? Cette méthode
    n'utilise ni la vitesse ni les secteurs : c'est un contrôle indépendant.
    """
    found: list[float | None] = []
    for moment in moments:
        found.append(_crossing(reference, other, moment, search_ms) if reference.covers(moment) else None)
    return found


def _crossing(reference: Track, other: Track, moment: float, search_ms: float) -> float | None:
    x, y = reference.at(moment)
    vx, vy = reference.velocity(moment)
    speed = hypot(vx, vy)
    if not speed:
        return None
    ux, uy = vx / speed, vy / speed
    first = max(bisect_right(other.times, moment - search_ms) - 1, 0)
    best: float | None = None
    for index in range(first, len(other.times) - 1):
        if other.times[index] > moment + search_ms:
            break
        dx, dy = other.xs[index] - x, other.ys[index] - y
        before = dx * ux + dy * uy
        after = (other.xs[index + 1] - x) * ux + (other.ys[index + 1] - y) * uy
        if before <= 0 < after and abs(dx * uy - dy * ux) <= MAX_ASIDE:
            share = -before / (after - before)
            crossed = other.times[index] + share * (other.times[index + 1] - other.times[index]) - moment
            if best is None or abs(crossed) < abs(best):
                best = crossed
    return best
