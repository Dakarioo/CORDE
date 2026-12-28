"""Valeurs attendues calculées à la main ou par une formule indépendante du code testé."""

import random
from math import isclose
from statistics import NormalDist, fmean, median

import pytest

from corde.analytics import statistics as st

DRAW = {"level": 0.95, "resamples": 1000, "seed": 7, "min_groups": 5}


def test_les_quantiles_interpolent_entre_les_rangs():
    assert st.quantile([4, 1, 3, 2], 0.5) == 2.5
    assert st.quantile([10, 20, 30, 40, 50], 0.1) == pytest.approx(14)
    assert st.quantile([7], 0.9) == 7


def test_une_valeur_aberrante_est_signalee_sans_fausser_le_seuil():
    # Écart type classique : 312, le seuil à 5 sigmas ne verrait rien.
    assert st.outliers([100, 101, 99, 100, 102, 98, 1000], limit=5) == [6]
    assert st.outliers([5, 5, 5, 5], limit=5) == []
    assert st.outliers([1, 9], limit=5) == []


def test_les_blocs_ne_melangent_jamais_deux_relais():
    values, keys = list(range(12)), ["a"] * 7 + ["b"] * 5
    assert st.blocks(values, keys, 3) == [[0, 1, 2], [3, 4, 5, 6], [7, 8, 9], [10, 11]]
    assert st.blocks([1, 2, 3, 4, 5, 6], ["a"] * 6, 5) == [[1, 2, 3, 4, 5, 6]]
    assert st.blocks([1, 2], ["a", "b"], 5) == [[1], [2]]
    assert st.blocks([], [], 5) == []


def test_le_bootstrap_est_reproductible_et_encadre_l_estimation():
    groups = [[1.0, 2.0], [2.0, 3.0], [1.5], [2.5, 2.0], [3.0], [1.0, 1.5]]
    first, second = st.bootstrap(groups, **DRAW), st.bootstrap(groups, **DRAW)
    assert first == second
    assert first.low <= first.estimate <= first.high
    assert (first.observations, first.groups) == (10, 6)
    assert first.excludes_zero


def test_trop_peu_de_groupes_donne_une_estimation_sans_intervalle():
    found = st.bootstrap([[1.0, 2.0, 3.0]], **DRAW)
    assert (found.estimate, found.low, found.high, found.excludes_zero) == (2, None, None, None)
    assert st.bootstrap([[], []], **DRAW) is None


def test_l_intervalle_par_groupes_est_plus_large_quand_les_tours_se_ressemblent():
    """Dix groupes de dix tours presque identiques valent dix observations, pas cent."""
    draw = random.Random(3)
    groups = [[centre + draw.gauss(0, 0.01) for _ in range(10)] for centre in (draw.gauss(0, 1) for _ in range(10))]
    grouped = st.bootstrap(groups, fmean, **DRAW)
    naive = st.bootstrap([[value] for group in groups for value in group], fmean, **DRAW)
    assert grouped.high - grouped.low > 2 * (naive.high - naive.low)


def test_l_intervalle_couvre_la_vraie_moyenne_a_peu_pres_au_niveau_annonce():
    draw, covered = random.Random(11), 0
    for _ in range(100):
        sample = [[draw.gauss(5, 2)] for _ in range(30)]
        found = st.bootstrap(sample, fmean, level=0.95, resamples=300, seed=1, min_groups=5)
        covered += found.low <= 5 <= found.high
    assert 86 <= covered <= 100  # 95 attendus, le bootstrap par quantiles étant un peu étroit sur 30 valeurs


def test_les_bornes_s_elargissent_quand_les_groupes_sont_peu_nombreux():
    # Quantiles de Student à 97,5 %, lus dans une table : 2,776 (4 ddl), 2,447 (6), 2,093 (19).
    for groups, student in ((5, 2.776), (7, 2.447), (20, 2.093)):
        expected = NormalDist().cdf(-((groups / (groups - 1)) ** 0.5) * student)
        assert st._tail(0.95, groups) == pytest.approx(expected, rel=0.03)
    assert st._tail(0.95, 100_000) == pytest.approx(0.025, abs=1e-4)


def test_des_tours_correles_gardent_un_intervalle_honnete_par_blocs():
    """Autocorrélation de 0,4, la médiane observée entre coéquipiers : tour par tour, l'intervalle est trop étroit."""
    draw, covered, trials = random.Random(4), {"blocs": 0, "naïf": 0}, 150
    options = {"level": 0.95, "resamples": 200, "seed": 1, "min_groups": 5}
    for _ in range(trials):
        laps, value = [], draw.gauss(0, 1)
        for _ in range(50):
            value = 0.4 * value + (1 - 0.4**2) ** 0.5 * draw.gauss(0, 1)
            laps.append(value)
        for name, groups in (("blocs", st.blocks(laps, [0] * 50, 5)), ("naïf", [[lap] for lap in laps])):
            found = st.bootstrap(groups, **options)
            covered[name] += found.low <= 0 <= found.high
    assert covered["blocs"] / trials >= 0.88 > covered["naïf"] / trials + 0.02


def test_l_ecart_entre_deux_saisons_non_appariees():
    before, after = [[1.0], [1.1], [0.9], [1.0], [1.2]], [[0.5], [0.6], [0.4], [0.5], [0.45]]
    found = st.bootstrap_difference(before, after, **DRAW)
    assert found.estimate == pytest.approx(-0.5)
    assert found.high < 0
    assert st.bootstrap_difference(before, after[:2], **DRAW).low is None
    assert st.bootstrap_difference(before, [], **DRAW) is None


def test_des_tours_correles_valent_moins_que_leur_nombre():
    steady = [float(index) for index in range(50)]
    assert st.autocorrelation(steady) > 0.9
    assert st.effective_size(steady) < 5
    alternating = [1.0, -1.0] * 25
    assert st.autocorrelation(alternating) == pytest.approx(-0.98, abs=0.01)
    assert st.effective_size(alternating) == 50  # une corrélation négative ne fait pas plus de tours qu'il n'y en a
    assert st.effective_size([1.0, 2.0]) is None
    assert st.autocorrelation([4.0] * 10) is None


def test_le_test_du_signe_suit_la_loi_binomiale():
    # 9 succès sur 10 : 2 × (10 + 1) / 1024.
    assert st.sign_test([1] * 9 + [-1]) == pytest.approx(22 / 1024)
    assert st.sign_test([1, -1, 0]) == 1  # une égalité ne compte pas
    assert st.sign_test([0, 0]) is None


def test_les_rangs_ex_aequo_partagent_leur_moyenne():
    assert st.ranks([10, 30, 20, 30]) == [1, 3.5, 2, 3.5]


def test_la_correlation_des_rangs_sur_des_cas_connus():
    assert st.spearman([1, 2, 3, 4], [10, 100, 1000, 10000]) == pytest.approx(1)
    assert st.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1)
    # Sans ex æquo : 1 - 6 Σd² / n(n² - 1), avec Σd² = 8 et n = 5.
    assert st.spearman([1, 2, 3, 4, 5], [2, 1, 4, 5, 3]) == pytest.approx(1 - 6 * 8 / 120)
    assert st.spearman([1, 2], [2, 1]) is None
    assert st.spearman([1, 1, 1], [1, 2, 3]) is None


def test_l_echelle_robuste_retrouve_l_ecart_type_d_une_loi_normale():
    values = [NormalDist(0, 3).inv_cdf((index + 0.5) / 2001) for index in range(2001)]
    centre = median(values)
    assert isclose(st.MAD_TO_SIGMA * median(abs(value - centre) for value in values), 3, rel_tol=0.01)
