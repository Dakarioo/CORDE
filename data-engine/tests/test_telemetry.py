"""La comparaison de télémétrie est vérifiée sur des tours dont on connaît la réponse exacte."""

import pytest

from corde.analytics.telemetry import NotEnoughSamples, Sample, SampledLap, compare


def steady(speed_kmh: float, lap_time_ms: int, step_ms: int = 250, **extra) -> SampledLap:
    samples = [Sample(float(at), speed_kmh) for at in range(-500, lap_time_ms + 501, step_ms)]
    return SampledLap(samples, lap_time_ms, **extra)


def test_la_distance_d_un_tour_a_vitesse_constante_est_exacte():
    [trace] = compare([steady(180, 60_000)], 11).traces
    assert trace[-1].distance_m == pytest.approx(3000)  # 50 m/s pendant 60 s
    assert trace[5].elapsed_ms == pytest.approx(30_000)


def test_l_ecart_final_est_celui_des_temps_au_tour():
    comparison = compare([steady(180, 60_000), steady(178.5, 60_504)], 50)
    assert comparison.delta(1)[0] == 0
    assert comparison.delta(1)[-1] == pytest.approx(504)


def test_les_fins_de_secteur_mesurees_corrigent_un_capteur_qui_derive():
    """B lit 5 % trop vite dans le premier secteur : sans calage, il semblerait en avance à tort."""
    honest = steady(180, 60_000, sector_ends_ms=(20_000, 40_000))
    skewed = SampledLap(
        [Sample(s.at_ms, 189 if s.at_ms < 20_000 else 180) for s in honest.samples], 60_000, (20_000, 40_000)
    )
    anchored = compare([honest, skewed], 301)
    assert max(abs(gap) for gap in anchored.delta(1)) < 60
    assert anchored.drift_before_anchoring_ms > 300
    free = compare([steady(180, 60_000), SampledLap(skewed.samples, 60_000)], 301)
    assert max(abs(gap) for gap in free.delta(1)) > 300
    assert free.drift_before_anchoring_ms is None


def test_un_trou_de_mesure_reste_un_trou():
    full = steady(180, 60_000)
    holed = SampledLap([s for s in full.samples if not 30_000 < s.at_ms < 33_000], 60_000)
    comparison = compare([full, holed], 61, max_gap_ms=1500)
    unknown = [round(point.elapsed_ms / 1000) for point in comparison.traces[1] if point.in_gap]
    assert unknown == [30, 31, 32]
    assert comparison.traces[1][31].speed_kmh is None
    assert comparison.delta(1)[31] is None
    assert comparison.delta(1)[34] == pytest.approx(0)


def test_un_tour_mal_couvert_est_refuse():
    short = SampledLap([Sample(0.0, 200), Sample(250.0, 200)], 60_000)
    with pytest.raises(NotEnoughSamples):
        compare([short], 10)
