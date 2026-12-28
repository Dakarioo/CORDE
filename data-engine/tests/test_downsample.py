"""Réduction des tracés : les événements restent, l'erreur est bornée, aucun trou n'est comblé."""

import random
from dataclasses import dataclass, replace
from itertools import pairwise

import pytest

from corde.analytics.telemetry import AlignedSample
from corde.web_exports.downsample import select, time_error


@dataclass(frozen=True)
class Point:
    at_ms: float
    speed_kmh: float
    throttle_pct: int | None = 100
    brake_pct: int | None = 0
    gear: int | None = 8


def lap(seed: int) -> list[Point]:
    """Tour plausible : lignes droites, freinages brefs, mesures irrégulières comme celles d'OpenF1."""
    rng = random.Random(seed)
    points, at, speed = [], 0.0, 200.0
    for _ in range(300):
        braking = rng.random() < 0.15
        speed = max(60.0, min(330.0, speed + (-rng.uniform(20, 60) if braking else rng.uniform(0, 12))))
        throttle = 0 if braking else rng.choice([60, 100, 100])
        points.append(Point(at, round(speed), throttle, 100 if braking else 0, max(1, round(speed / 42))))
        at += rng.choice([120, 240, 240, 280, 360])
    return points


def reduce(points, **options):
    return select(points, **({"max_points": 400, "speed_tolerance_kmh": 3.0, "max_gap_ms": 1500} | options))


@pytest.mark.parametrize("seed", range(5))
def test_l_erreur_annoncee_est_l_erreur_reelle_et_reste_sous_la_tolerance(seed):
    points = lap(seed)
    chosen = reduce(points)
    worst = 0.0
    for left, right in pairwise(chosen.indexes):
        a, b = points[left], points[right]
        for point in points[left + 1 : right]:
            expected = a.speed_kmh + (point.at_ms - a.at_ms) / (b.at_ms - a.at_ms) * (b.speed_kmh - a.speed_kmh)
            worst = max(worst, abs(point.speed_kmh - expected))
    assert worst == pytest.approx(chosen.max_speed_error_kmh)
    assert worst <= 3.0


@pytest.mark.parametrize("seed", range(5))
def test_frein_et_rapport_se_reconstituent_exactement(seed):
    points = lap(seed)
    kept = reduce(points).indexes
    for left, right in pairwise(kept):
        for point in points[left:right]:
            assert (point.brake_pct, point.gear) == (points[left].brake_pct, points[left].gear)


def test_un_freinage_d_une_seule_mesure_survit_a_un_budget_minuscule():
    points = [Point(240.0 * n, 250.0) for n in range(200)]
    points[77] = replace(points[77], brake_pct=100, throttle_pct=0)
    chosen = reduce(points, max_points=3)
    assert {0, 76, 77, 78, 199} <= set(chosen.indexes)


def test_le_budget_limite_les_points_ajoutes_et_l_erreur_restante_est_dite():
    points = [Point(240.0 * n, 200 + 0.01 * n * n, gear=8) for n in range(100)]
    free, tight = reduce(points, speed_tolerance_kmh=0.5), reduce(points, speed_tolerance_kmh=0.5, max_points=3)
    assert free.max_speed_error_kmh <= 0.5 < tight.max_speed_error_kmh
    assert len(tight.indexes) == 3 < len(free.indexes) < len(points)


def test_les_bords_d_un_trou_sont_gardes_et_le_trou_est_signale():
    points = [Point(240.0 * n + (3000 if n >= 50 else 0), 250.0) for n in range(100)]
    chosen = reduce(points)
    assert chosen.gaps == [(49 * 240.0, 50 * 240.0 + 3000)]
    assert {49, 50} <= set(chosen.indexes)


def test_l_erreur_de_temps_annoncee_est_celle_d_une_lecture_a_meme_position():
    """Trois mesures : à mi-distance l'horloge marque 1 500 ms, une droite entre les bords en lirait 1 000."""
    samples = [
        AlignedSample(at, position, 0.0, 200.0, 100, 0, 8, 11_000)
        for at, position in ((0.0, 0.0), (1500.0, 0.5), (2000.0, 1.0))
    ]
    assert time_error(samples, [0, 2]) == pytest.approx(500)
    assert time_error(samples, [0, 1, 2]) == 0
