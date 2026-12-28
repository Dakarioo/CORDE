"""Combien de fois un intervalle annoncé à 95 % contient-il la vraie valeur ? Simulation sur des médianes connues.

    uv run python scripts/measure_intervals.py

Deux méthodes : chaque observation tirée seule avec des bornes à 2,5 et 97,5 %, puis celle du moteur (groupes entiers,
bornes élargies selon la loi de Student). Environ dix secondes.
"""

from __future__ import annotations

import random
import sys
from collections.abc import Callable

from corde.analytics.statistics import blocks, bootstrap, quantile

TRIALS, RESAMPLES, LAPS, BLOCK = 300, 300, 50, 5


def laps(draw: random.Random, link: float) -> list[float]:
    """Série centrée sur zéro, dont chaque valeur ressemble à la précédente (autocorrélation `link`)."""
    found, value = [], draw.gauss(0, 1)
    for _ in range(LAPS):
        value = link * value + (1 - link**2) ** 0.5 * draw.gauss(0, 1)
        found.append(value)
    return found


def simple(values: list[float]) -> bool:
    draw = random.Random(5)
    medians = [quantile(draw.choices(values, k=len(values)), 0.5) for _ in range(RESAMPLES)]
    return quantile(medians, 0.025) <= 0 <= quantile(medians, 0.975)


def retained(groups: list[list[float]]) -> bool:
    found = bootstrap(groups, level=0.95, resamples=RESAMPLES, seed=5, min_groups=5)
    return bool(found and found.low is not None and found.high is not None and found.low <= 0 <= found.high)


def main() -> int:
    draw = random.Random(2)
    cases: list[tuple[str, Callable[[], list[float]], int]] = [
        *((f"{count} Grands Prix indépendants", lambda n=count: [draw.gauss(0, 1) for _ in range(n)], 1)
          for count in (5, 7, 10, 20)),
        *((f"{LAPS} tours, autocorrélation {link}", lambda link=link: laps(draw, link), BLOCK)
          for link in (0.0, 0.3, 0.5, 0.7)),
    ]  # fmt: skip
    print("| Situation simulée | Tirage simple | Méthode retenue |\n| --- | ---: | ---: |")
    for name, make, length in cases:
        samples = [make() for _ in range(TRIALS)]
        scores = (
            sum(map(simple, samples)),
            sum(retained(blocks(values, [0] * len(values), length)) for values in samples),
        )
        print(f"| {name} | " + " | ".join(f"{100 * score / TRIALS:.0f} %" for score in scores) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
