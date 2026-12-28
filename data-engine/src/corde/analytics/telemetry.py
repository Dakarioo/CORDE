"""Comparaison de tours échantillonnés à environ 4 Hz.

Aucune source ne fournit la distance parcourue : elle est estimée en intégrant la vitesse, avec une dérive de
l'ordre du pour cent. Deux tours alignés sur cette seule estimation montrent des écarts faux de plus de 100 ms.
Les fins de secteur, elles, sont chronométrées : elles servent de points de calage communs. L'écart est donc
mesuré à chaque fin de secteur et à l'arrivée, estimé entre les deux.

La vitesse manque parfois pendant plusieurs secondes, ou se fige sur sa dernière valeur. Une droite entre deux mesures
éloignées fausserait alors tout le secteur : dans un tel trou, la distance vient des coordonnées de la voiture.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from itertools import groupby, pairwise

KMH_TO_M_PER_MS = 1 / 3600
FROZEN_SAMPLES = 3


class NotEnoughSamples(Exception):
    pass


@dataclass(frozen=True)
class Sample:
    at_ms: float  # depuis le début du tour ; négatif avant la ligne
    speed_kmh: float
    throttle_pct: int | None = None
    brake_pct: int | None = None
    gear: int | None = None
    rpm: int | None = None


@dataclass(frozen=True)
class SampledLap:
    samples: list[Sample]
    lap_time_ms: int
    # Instants chronométrés de fin de secteur, hors arrivée. Vide si la source ne les donne pas.
    sector_ends_ms: tuple[int, ...] = ()
    # Instants et distance cumulée en mètres d'après les coordonnées. Ne sert que dans les trous de la vitesse.
    path: tuple[list[float], list[float]] | None = None


@dataclass(frozen=True)
class TracePoint:
    position: float  # position commune sur le tour, de 0 à 1
    distance_m: float
    elapsed_ms: float
    in_gap: bool  # aucune mesure à proximité : vitesse, pédales et rapport sont inconnus
    speed_kmh: float | None
    throttle_pct: int | None
    brake_pct: int | None
    gear: int | None
    rpm: int | None = None


@dataclass(frozen=True)
class AlignedSample:
    """Mesure d'origine située sur le tour. Aucune valeur n'est moyennée, sauf la vitesse aux deux bornes du tour."""

    at_ms: float
    position: float
    distance_m: float
    speed_kmh: float
    throttle_pct: int | None
    brake_pct: int | None
    gear: int | None
    rpm: int | None


@dataclass(frozen=True)
class Comparison:
    traces: list[list[TracePoint]]
    # Plus grand écart entre estimation et mesure aux fins de secteur si l'on n'avait pas calé les tours.
    # None sans secteurs : l'erreur existe alors, mais rien ne permet de la chiffrer.
    drift_before_anchoring_ms: float | None

    def delta(self, index: int) -> list[float | None]:
        """Temps du tour `index` moins temps du premier, à même position (positif = plus lent)."""
        return [
            None if a.in_gap or b.in_gap else b.elapsed_ms - a.elapsed_ms
            for a, b in zip(self.traces[0], self.traces[index], strict=True)
        ]


def slower(a: TracePoint, b: TracePoint) -> float:
    """Vitesse de la voiture la plus lente des deux, hors d'un trou de mesure."""
    return min(a.speed_kmh or 0.0, b.speed_kmh or 0.0)


def interpolate(xs: list[float], ys: list[float], x: float) -> float:
    if not xs[0] <= x <= xs[-1]:
        raise NotEnoughSamples(f"{x:.0f} est hors de [{xs[0]:.0f}, {xs[-1]:.0f}]")
    index = min(bisect_right(xs, x), len(xs) - 1)
    x0, x1, y0, y1 = xs[index - 1], xs[index], ys[index - 1], ys[index]
    return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def without_frozen(samples: list[Sample]) -> list[Sample]:
    """Retire les mesures figées, qui deviennent un trou.

    OpenF1 répète parfois sa dernière mesure pendant que la voiture continue : 26 s à 189 km/h au tour de pole de Suzuka
    2026. Le régime moteur varie sans cesse : trois mesures de suite identiques sur les cinq canaux n'en sont qu'une.
    """
    kept = []
    for _, group in groupby(samples, key=lambda s: (s.speed_kmh, s.throttle_pct, s.brake_pct, s.gear, s.rpm)):
        repeated = list(group)
        is_frozen = len(repeated) >= FROZEN_SAMPLES and repeated[0].rpm
        kept += repeated[:1] if is_frozen else repeated
    return kept


class _Profile:
    """Vitesse et distance estimée d'un tour en fonction du temps."""

    def __init__(self, lap: SampledLap, max_gap_ms: float) -> None:
        self.lap = lap
        self.max_gap_ms = max_gap_ms
        self.samples = sorted(lap.samples, key=lambda sample: sample.at_ms)
        if len(self.samples) < 2:
            raise NotEnoughSamples(f"{len(self.samples)} échantillon(s)")
        self.sample_times = [sample.at_ms for sample in self.samples]
        speeds = [sample.speed_kmh for sample in self.samples]
        end = float(lap.lap_time_ms)
        # Les bornes du tour tombent entre deux mesures : leur vitesse est interpolée.
        self.times = [0.0, *(moment for moment in self.sample_times if 0 < moment < end), end]
        self.speeds = [interpolate(self.sample_times, speeds, moment) for moment in self.times]
        self.distances = [0.0]
        for (start, stop), (v0, v1) in zip(pairwise(self.times), pairwise(self.speeds), strict=True):
            # Sous ce seuil, une droite entre deux vitesses reste plus juste que les coordonnées : mesuré par
            # `scripts/measure_alignment.py`.
            bridged = self._bridge(start, stop) if stop - start > max_gap_ms else None
            estimated = (v0 + v1) / 2 * (stop - start) * KMH_TO_M_PER_MS
            self.distances.append(self.distances[-1] + (estimated if bridged is None else bridged))
        if not self.length:
            raise NotEnoughSamples("vitesse toujours nulle")

    def _bridge(self, start: float, stop: float) -> float | None:
        times, metres = self.lap.path or ([], [])
        if len(times) < 2 or start < times[0] or stop > times[-1]:
            return None
        return interpolate(times, metres, stop) - interpolate(times, metres, start)

    @property
    def length(self) -> float:
        return self.distances[-1]

    def distance_at(self, moment: float) -> float:
        return interpolate(self.times, self.distances, moment)

    def moment_at(self, distance: float) -> float:
        return interpolate(self.distances, self.times, min(max(distance, 0.0), self.length))

    def point(self, position: float, distance: float) -> TracePoint:
        moment = self.moment_at(distance)
        after = bisect_right(self.sample_times, moment)
        held = self.samples[max(after - 1, 0)]
        if after < len(self.samples) and self.samples[after].at_ms - held.at_ms > self.max_gap_ms:
            return TracePoint(position, distance, moment, True, None, None, None, None)
        # Pédales et rapport sont des états : on garde la dernière mesure connue, sans moyenne inventée.
        return TracePoint(
            position=position,
            distance_m=distance,
            elapsed_ms=moment,
            in_gap=False,
            speed_kmh=interpolate(self.times, self.speeds, moment),
            throttle_pct=held.throttle_pct,
            brake_pct=held.brake_pct,
            gear=held.gear,
            rpm=held.rpm,
        )


def _landmarks(profiles: list[_Profile]) -> tuple[list[float], list[list[float]]]:
    """Positions communes des repères (départ, fins de secteur, arrivée) et distances estimées de chaque tour."""
    laps = [profile.lap for profile in profiles]
    counts = {len(lap.sector_ends_ms) for lap in laps}
    sectors = counts.pop() if len(counts) == 1 else 0
    # Position commune de chaque fin de secteur : moyenne des estimations de tous les tours.
    marks = [
        [profile.distance_at(profile.lap.sector_ends_ms[index]) for profile in profiles] for index in range(sectors)
    ]
    shared = [
        0.0,
        *(sum(d / p.length for d, p in zip(mark, profiles, strict=True)) / len(profiles) for mark in marks),
        1.0,
    ]
    return shared, marks


def align(laps: list[SampledLap], max_gap_ms: float = 1500) -> list[list[AlignedSample]]:
    """Situe chaque mesure de chaque tour sur une position commune, pour comparer ensuite n'importe quels tours."""
    profiles = [_Profile(lap, max_gap_ms) for lap in laps]
    shared, marks = _landmarks(profiles)
    aligned = []
    for number, profile in enumerate(profiles):
        own = [0.0, *(mark[number] for mark in marks), profile.length]
        samples = []
        for moment, speed, distance in zip(profile.times, profile.speeds, profile.distances, strict=True):
            held = profile.samples[max(bisect_right(profile.sample_times, moment) - 1, 0)]
            position = interpolate(own, shared, distance)
            states = (held.throttle_pct, held.brake_pct, held.gear, held.rpm)
            samples.append(AlignedSample(moment, position, distance, speed, *states))
        aligned.append(samples)
    return aligned


def compare(laps: list[SampledLap], points: int, max_gap_ms: float = 1500) -> Comparison:
    """Rééchantillonne des tours du même circuit sur une grille commune ; le premier est la référence."""
    profiles = [_Profile(lap, max_gap_ms) for lap in laps]
    shared, marks = _landmarks(profiles)
    grid = [step / (points - 1) for step in range(points)]
    traces = []
    for number, profile in enumerate(profiles):
        own = [0.0, *(mark[number] for mark in marks), profile.length]
        traces.append([profile.point(position, interpolate(shared, own, position)) for position in grid])
    return Comparison(traces, _drift(profiles, marks) if marks and len(profiles) > 1 else None)


def held_out_errors(laps: list[SampledLap], max_gap_ms: float = 1500) -> list[float]:
    """Erreur commise à chaque fin de secteur quand on la retire des repères, par rapport au premier tour.

    Entre deux repères, l'écart n'est mesuré par rien. Retirer un repère connu donne l'ordre de grandeur de cette
    erreur, plutôt majoré : l'intervalle sans repère est alors plus long que dans le calcul publié.
    """
    if len({len(lap.sector_ends_ms) for lap in laps}) != 1 or not laps[0].sector_ends_ms:
        return []
    reference, *others = [_Profile(lap, max_gap_ms) for lap in laps]
    errors = []
    for removed, reference_end in enumerate(reference.lap.sector_ends_ms):
        for other in others:
            known = [
                [0.0, *(p.distance_at(end) for n, end in enumerate(p.lap.sector_ends_ms) if n != removed), p.length]
                for p in (reference, other)
            ]
            distance = interpolate(*known, reference.distance_at(reference_end))
            errors.append(other.moment_at(distance) - other.lap.sector_ends_ms[removed])
    return errors


def _drift(profiles: list[_Profile], marks: list[list[float]]) -> float:
    reference, *others = profiles
    errors = []
    for index, mark in enumerate(marks):
        position = mark[0] / reference.length
        reference_end = reference.lap.sector_ends_ms[index]
        for other in others:
            estimated = other.moment_at(position * other.length) - reference_end
            measured = other.lap.sector_ends_ms[index] - reference_end
            errors.append(abs(estimated - measured))
    return max(errors)
