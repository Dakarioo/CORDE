"""Statistiques descriptives robustes et incertitudes. Fonctions pures, sans dépendance, au tirage reproductible.

Deux tours qui se suivent se ressemblent : trafic, pneus et piste changent lentement. Les traiter comme des
observations indépendantes donnerait des intervalles trop étroits. Les intervalles sont donc obtenus en retirant des
groupes entiers (relais, blocs de tours, Grands Prix), et `effective_size` dit ce que valent vraiment les tours.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import comb, floor, sqrt
from statistics import fmean, median, stdev

MAD_TO_SIGMA = 1.4826  # écart absolu médian ramené à un écart type, pour une loi normale

Groups = Sequence[Sequence[float]]


def quantile(values: Sequence[float], share: float) -> float:
    """Interpolation linéaire entre rangs, comme `quantile_cont` de DuckDB."""
    ordered = sorted(values)
    place = share * (len(ordered) - 1)
    low = floor(place)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (place - low)


@dataclass(frozen=True)
class Summary:
    count: int
    mean: float
    median: float
    stddev: float | None  # vide sous deux valeurs
    iqr: float
    p10: float
    p90: float


def summarise(values: Sequence[float]) -> Summary | None:
    if not values:
        return None
    return Summary(
        count=len(values),
        mean=fmean(values),
        median=median(values),
        stddev=stdev(values) if len(values) > 1 else None,
        iqr=quantile(values, 0.75) - quantile(values, 0.25),
        p10=quantile(values, 0.10),
        p90=quantile(values, 0.90),
    )


def outliers(values: Sequence[float], limit: float) -> list[int]:
    """Indices des valeurs à plus de `limit` écarts types robustes de la médiane. Elles sont signalées, pas retirées."""
    if len(values) < 3:
        return []
    centre = median(values)
    spread = MAD_TO_SIGMA * median(abs(value - centre) for value in values)
    return [index for index, value in enumerate(values) if spread and abs(value - centre) > limit * spread]


@dataclass(frozen=True)
class Interval:
    estimate: float
    low: float | None  # vide si trop peu de groupes pour un intervalle
    high: float | None
    observations: int
    groups: int

    @property
    def excludes_zero(self) -> bool | None:
        return None if self.low is None or self.high is None else self.low > 0 or self.high < 0


def bootstrap(
    groups: Groups,
    statistic: Callable[[Sequence[float]], float] = median,
    *,
    level: float,
    resamples: int,
    seed: int,
    min_groups: int,
) -> Interval | None:
    """Intervalle par rééchantillonnage de groupes entiers, tirés avec remise.

    Sous `min_groups` groupes, seule l'estimation est donnée : trop peu de tirages différents existent.
    """
    filled = [list(group) for group in groups if group]
    pooled = [value for group in filled for value in group]
    if not pooled:
        return None
    estimate = statistic(pooled)
    if len(filled) < min_groups:
        return Interval(estimate, None, None, len(pooled), len(filled))
    draw = random.Random(seed)
    found = [
        statistic([value for group in draw.choices(filled, k=len(filled)) for value in group]) for _ in range(resamples)
    ]
    tail = (1 - level) / 2
    return Interval(estimate, quantile(found, tail), quantile(found, 1 - tail), len(pooled), len(filled))


def bootstrap_difference(
    first: Groups, second: Groups, *, level: float, resamples: int, seed: int, min_groups: int
) -> Interval | None:
    """Médiane du second échantillon moins médiane du premier, quand rien ne relie leurs observations deux à deux."""
    samples = [[list(group) for group in groups if group] for groups in (first, second)]
    pooled = [[value for group in groups for value in group] for groups in samples]
    if not all(pooled):
        return None
    estimate = median(pooled[1]) - median(pooled[0])
    observations, count = sum(map(len, pooled)), min(map(len, samples))
    if count < min_groups:
        return Interval(estimate, None, None, observations, count)
    draw = random.Random(seed)

    def resample(groups: list[list[float]]) -> float:
        return median([value for group in draw.choices(groups, k=len(groups)) for value in group])

    found = [-resample(samples[0]) + resample(samples[1]) for _ in range(resamples)]
    tail = (1 - level) / 2
    return Interval(estimate, quantile(found, tail), quantile(found, 1 - tail), observations, count)


def blocks(values: Sequence[float], keys: Sequence[object], length: int) -> list[list[float]]:
    """Blocs de `length` valeurs consécutives, sans jamais réunir deux clés (deux relais, par exemple).

    Un reste plus court que la moitié d'un bloc rejoint le précédent : un tour isolé n'est pas un groupe.
    """
    runs: list[list[float]] = []
    for index, value in enumerate(values):
        if index and keys[index] == keys[index - 1]:
            runs[-1].append(value)
        else:
            runs.append([value])
    found: list[list[float]] = []
    for run in runs:
        parts = [run[start : start + length] for start in range(0, len(run), length)]
        if len(parts) > 1 and len(parts[-1]) < length / 2:
            rest = parts.pop()
            parts[-1] += rest
        found += parts
    return found


def autocorrelation(values: Sequence[float]) -> float | None:
    """Ressemblance entre une valeur et la suivante, de -1 à 1."""
    if len(values) < 4:
        return None
    centre = fmean(values)
    total = sum((value - centre) ** 2 for value in values)
    return sum((a - centre) * (b - centre) for a, b in pairwise(values)) / total if total else None


def effective_size(values: Sequence[float]) -> float | None:
    """Nombre d'observations indépendantes qui porteraient autant d'information (modèle autorégressif d'ordre 1)."""
    link = autocorrelation(values)
    if link is None:
        return None
    link = min(max(link, 0.0), 0.99)  # une corrélation négative ne rend pas l'échantillon plus grand
    return len(values) * (1 - link) / (1 + link)


def sign_test(differences: Sequence[float]) -> float | None:
    """Probabilité d'un partage au moins aussi déséquilibré si chaque signe avait une chance sur deux.

    N'a de sens que sur des observations indépendantes : un écart par Grand Prix, jamais un écart par tour.
    """
    signs = [value > 0 for value in differences if value]
    if not signs:
        return None
    count = len(signs)
    extreme = max(sum(signs), count - sum(signs))
    return min(1.0, 2 * sum(comb(count, k) for k in range(extreme, count + 1)) / 2**count)


def theil_sen(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Pente médiane de toutes les paires : un tour gêné par le trafic ne la déplace presque pas."""
    slopes = [(ys[j] - ys[i]) / (xs[j] - xs[i]) for i in range(len(xs)) for j in range(i) if xs[i] != xs[j]]
    return median(slopes) if slopes else None


def ranks(values: Sequence[float]) -> list[float]:
    """Rangs à partir de 1 ; les ex æquo se partagent leur rang moyen."""
    order = sorted(range(len(values)), key=values.__getitem__)
    found = [0.0] * len(values)
    start = 0
    while start < len(order):
        stop = start
        while stop + 1 < len(order) and values[order[stop + 1]] == values[order[start]]:
            stop += 1
        for place in range(start, stop + 1):
            found[order[place]] = (start + stop) / 2 + 1
        start = stop + 1
    return found


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Corrélation des rangs. Exploratoire : elle décrit une association, jamais une cause."""
    if len(xs) < 3:
        return None
    a, b = ranks(xs), ranks(ys)
    centre = fmean(a)
    spread_a, spread_b = (sqrt(sum((value - centre) ** 2 for value in found)) for found in (a, b))
    if not spread_a or not spread_b:
        return None
    return sum((p - centre) * (q - centre) for p, q in zip(a, b, strict=True)) / (spread_a * spread_b)
