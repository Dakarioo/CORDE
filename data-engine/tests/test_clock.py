"""L'horloge d'un tour et l'écart par coordonnées, sur un circuit dont tous les instants de passage sont connus."""

import pytest
from synthetic import LENGTH, Lap

from corde.analytics.clock import MAX_ASIDE, Track, clock_offsets, coordinate_delta, shift
from corde.analytics.telemetry import Sample, SampledLap, compare, held_out_errors


def sampled(lap: Lap, step_ms: int = 100) -> tuple[SampledLap, Track]:
    moments = lap.instants(step_ms)
    dated = [moment + lap.late_ms for moment in moments]
    places = [lap.place(moment) for moment in moments]
    samples = [Sample(at, lap.speed(moment)) for at, moment in zip(dated, moments, strict=True)]
    track = Track(dated, [x for x, _ in places], [y for _, y in places])
    return SampledLap(samples, lap.time_ms, lap.sector_ends_ms), track


def test_le_retard_de_chaque_horloge_est_retrouve():
    laps = [Lap(late_ms=late) for late in (0, 0, 300, -120, 0)]
    found = clock_offsets([sampled(lap) for lap in laps], 3)
    assert [clock.offset_ms for clock in found] == pytest.approx([0, 0, 300, -120, 0], abs=3)
    assert all(clock.lines == 4 and clock.spread_ms < 2 for clock in found)


def test_une_voiture_plus_lente_n_est_pas_prise_pour_une_horloge_en_retard():
    laps = [Lap(), Lap(), Lap(slow_mps=40), Lap(slow_mps=45)]
    found = clock_offsets([sampled(lap) for lap in laps], 3)
    assert [clock.offset_ms for clock in found] == pytest.approx([0, 0, 0, 0], abs=5)


def test_sans_assez_de_tours_aucune_correction_n_est_inventee():
    assert clock_offsets([sampled(Lap()), sampled(Lap(late_ms=300))], 3) == [None, None]


def test_un_tour_sans_secteurs_ou_sans_position_n_est_pas_corrige():
    complete = [sampled(Lap()) for _ in range(3)]
    lap, track = sampled(Lap())
    found = clock_offsets([*complete, (SampledLap(lap.samples, lap.lap_time_ms), track), (lap, Track([], [], []))], 3)
    assert [clock is None for clock in found] == [False, False, False, True, True]


def test_une_coordonnee_aberrante_est_ecartee_du_consensus():
    laps = [sampled(Lap()) for _ in range(3)]
    lap, track = sampled(Lap(late_ms=200))
    away = Track(track.times, [x + 3 * MAX_ASIDE for x in track.xs], [y + 3 * MAX_ASIDE for y in track.ys])
    found = clock_offsets([*laps, (lap, away)], 3)
    assert found[3] is None or found[3].lines < 4
    assert [clock.offset_ms for clock in found[:3]] == pytest.approx([0, 0, 0], abs=3)


def test_apres_correction_l_ecart_progressif_est_l_ecart_reel():
    """B est plus lent entre 1 000 et 2 000 m : 2 222 ms perdus, tous dans cette zone, malgré 300 ms d'horloge."""
    a, b = Lap(), Lap(slow_mps=45, late_ms=300)
    pairs = [sampled(lap) for lap in (a, b, Lap(), Lap())]
    clocks = clock_offsets(pairs, 3)
    laps = [shift(lap, clock.offset_ms) for (lap, _), clock in zip(pairs, clocks, strict=True)]
    delta = compare(laps[:2], 301).delta(1)
    for index, distance in ((0, 0), (60, 600), (100, 1000), (150, 1500), (200, 2000), (250, 2500), (300, 3000)):
        assert delta[index] == pytest.approx(b.moment(distance) - a.moment(distance), abs=45), distance
    assert delta[-1] == pytest.approx(b.time_ms - a.time_ms, abs=1)
    # Sans correction, le même calcul place la perte au mauvais endroit.
    raw = compare([lap for lap, _ in pairs[:2]], 301).delta(1)
    truth = [b.moment(index * 10) - a.moment(index * 10) for index in range(301)]
    error = [max(abs(x - y) for x, y in zip(found, truth, strict=True)) for found in (delta, raw)]
    assert error[1] > 1.5 * error[0]


def test_l_ecart_par_coordonnees_seules_donne_la_meme_reponse():
    a, b = Lap(), Lap(slow_mps=45)
    (_, first), (_, second) = sampled(a), sampled(b)
    moments = [a.moment(distance) for distance in (300, 1500, 2700)]
    expected = [b.moment(distance) - a.moment(distance) for distance in (300, 1500, 2700)]
    assert coordinate_delta(first, second, moments) == pytest.approx(expected, abs=8)
    assert coordinate_delta(first, second, [first.times[-1] + 5000]) == [None]


def test_l_erreur_sur_repere_retire_voit_un_capteur_faux():
    honest = sampled(Lap())[0]
    skewed = SampledLap(
        [Sample(s.at_ms, s.speed_kmh * (1.05 if s.at_ms < 18_000 else 1)) for s in honest.samples],
        honest.lap_time_ms, honest.sector_ends_ms,
    )  # fmt: skip
    assert max(map(abs, held_out_errors([honest, honest]))) < 1
    assert max(map(abs, held_out_errors([honest, skewed]))) > 200
    assert held_out_errors([SampledLap(honest.samples, honest.lap_time_ms)] * 2) == []


def test_le_circuit_synthetique_est_coherent():
    lap = Lap(slow_mps=45)
    assert lap.time_ms == round(1000 * (2000 / 50 + 1000 / 45))
    assert lap.distance(lap.moment(1234.5)) == pytest.approx(1234.5)
    assert lap.distance(lap.moment(LENGTH)) == pytest.approx(LENGTH)
