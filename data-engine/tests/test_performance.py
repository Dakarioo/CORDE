"""Analyses de performance sur deux saisons synthétiques, puis sur le Grand Prix d'Abu Dhabi enregistré.

Les valeurs attendues sont recalculées ici à partir de la définition des tours, sans passer par le moteur.
"""

import json
from statistics import linear_regression, median

import polars as pl
import pytest
from conftest import _settings
from synthetic import (
    ABSENT,
    DRIFT,
    LAPS,
    OFFSETS,
    OPENING,
    POINTS,
    QUALIFYING_ONLY,
    RETIRED,
    SHIFTS,
    SLOW_LAP,
    WET,
    grid,
    lap_time,
    order,
    pits,
    write,
)

from corde.analytics.gold import build_gold
from corde.performance import PerformanceEngine
from corde.performance.analysis import NoData, UnknownSubject, units_of
from corde.performance.commands import ANALYSES, run_analysis
from corde.storage.lake import Lake

SEASON = [event for event in SHIFTS if event.startswith("evt_2026")]
USUAL = "evt_20260601"  # six pilotes au départ et à l'arrivée, sur le sec


def retained(event: str, driver: str) -> list[int]:
    """Tours retenus, d'après les règles écrites et non d'après le SQL."""
    if (event, driver) in ABSENT:
        return []
    last = 12 if (event, driver) in RETIRED else LAPS
    out = {1, 10, 11} | {lap + step for lap in pits(driver) for step in (0, 1)}
    if event == WET and driver == "a2":
        out |= {12, 13, 14}  # gommes pour le sec sur piste mouillée : 15 % plus lent que ses autres tours sur le sec
    return [lap for lap in range(1, last + 1) if lap not in out and (driver, lap) != SLOW_LAP]


def relative(event: str, driver: str) -> dict[int, float]:
    """Écart, en %, à la médiane des voitures qui ont un tour retenu au même numéro."""
    found = {}
    for lap in retained(event, driver):
        field = [lap_time(event, other, lap) for other in OFFSETS if lap in retained(event, other)]
        if len(field) >= 5:
            found[lap] = 100 * (lap_time(event, driver, lap) / median(field) - 1)
    return found


def paired(event: str, a: str, b: str) -> float:
    common = sorted(set(retained(event, a)) & set(retained(event, b)))
    return median(100 * (lap_time(event, b, lap) / lap_time(event, a, lap) - 1) for lap in common)


@pytest.fixture(scope="module")
def settings(tmp_path_factory):
    return write(_settings(tmp_path_factory.mktemp("performance")))


@pytest.fixture(scope="module")
def engine(settings):
    with PerformanceEngine.open(settings) as found:
        yield found


def by(rows: list[dict], *names: str) -> dict:
    return {tuple(row[name] for name in names) if len(names) > 1 else row[names[0]]: row for row in rows}


def test_une_course_aux_tours_non_confirmes_n_alimente_aucune_comparaison(tmp_path):
    """Miami 2025 : OpenF1 a perdu les tours 2 à 25, que Jolpica connaît. Le rythme du reste ne décrit pas la course."""
    settings = write(_settings(tmp_path))
    lake = Lake(settings.silver_dir)
    for event in (USUAL, "evt_20260701"):
        laps = lake.read("lap", season=2026, event=event)
        reference = laps.select("session_id", "driver_id", "lap_number", "lap_time_ms", position=pl.lit(1, pl.Int32))
        lake.write("lap_reference", reference, season=2026, event=event)
        if event == USUAL:
            lake.write("lap", laps.filter(~pl.col("lap_number").is_between(2, 9)), season=2026, event=event)
    build_gold(settings)
    with PerformanceEngine.open(settings) as engine:
        race = engine.analyze_race_pace(USUAL)
        assert race.results["drivers"] == []
        assert {item.reason for item in race.exclusions} == {"unconfirmed_race"}
        assert any("Jolpica" in warning for warning in race.warnings)
        duel = engine.compare_drivers(2026, "A1", "A2")
        paces = by(duel.results["events"], "event_id")
        assert paces[USUAL]["race_pace_delta_pct"] is None and paces[USUAL]["qualifying_delta_pct"] is not None
        assert paces["evt_20260701"]["race_pace_delta_pct"] == pytest.approx(
            paired("evt_20260701", "a1", "a2"), abs=1e-3
        )
        assert (
            by(engine.analyze_circuit("Ville").results["editions"], "event_id")[USUAL]["neutralised_laps_pct"] is None
        )
        season = engine.compare_driver_seasons("A1", [2026])
        assert season.results["seasons"][0]["events_with_pace"] == len(SEASON) - 1
        assert any("tours confirmés" in warning for warning in season.warnings)


# --- Rythme -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("event", SEASON)
def test_le_rythme_relatif_est_l_ecart_de_chaque_pilote_au_peloton(engine, event):
    rows = by(engine.analyze_race_pace(event).results["drivers"], "driver_id")
    for driver in OFFSETS:
        expected = relative(event, driver)
        if not expected:
            assert f"drv_{driver}" not in rows
            continue
        row = rows[f"drv_{driver}"]
        assert row["relative_laps"] == len(expected)
        assert row["relative_pace_pct"] == pytest.approx(median(expected.values()), abs=6e-4)


def test_sans_abandon_ni_forfait_le_rythme_relatif_vaut_l_ecart_programme(engine):
    rows = by(engine.analyze_race_pace(USUAL).results["drivers"], "driver_id")
    expected = OFFSETS | {"a2": OFFSETS["a2"] + SHIFTS[USUAL]}
    assert {d: rows[f"drv_{d}"]["relative_pace_pct"] for d in OFFSETS} == pytest.approx(expected, abs=1.1e-3)
    assert [row["race_pace_rank"] for row in engine.analyze_race_pace(USUAL).results["drivers"]] == [1, 2, 3, 4, 5, 6]


def test_chaque_tour_ecarte_garde_son_motif(engine):
    analysis = engine.analyze_race_pace(USUAL)
    found = {item.reason: item.count for item in analysis.exclusions}
    # Six premiers tours ; deux tours neutralisés par pilote ; un arrêt à 15 (cinq pilotes) ou à 20 (a2) ; un tour lent.
    # L'arrêt de a2 au tour 10 est compté comme neutralisation, le motif qui porte sur tout le peloton.
    assert found == {"first_lap": 6, "safety_car": 12, "in_lap": 6, "out_lap": 6, "slow_outlier": 1}
    timed, kept = analysis.observations["timed_laps"], sum(len(retained(USUAL, driver)) for driver in OFFSETS)
    assert timed == 6 * LAPS and timed - sum(found.values()) == kept


def test_les_vues_avant_et_apres_filtrage_sont_conservees(engine):
    filters = by(engine.analyze_race_pace(USUAL).results["drivers"], "driver_id")["drv_b1"]["filters"]
    assert {name: row["laps"] for name, row in filters.items()} == {
        "timed": 30, "structural": 25, "representative": 24,
    }  # fmt: skip
    assert filters["timed"]["mean_ms"] == round(sum(lap_time(USUAL, "b1", lap) for lap in range(1, 31)) / 30)
    assert filters["representative"]["median_ms"] == pytest.approx(
        median(lap_time(USUAL, "b1", lap) for lap in retained(USUAL, "b1")), abs=0.5
    )
    assert filters["timed"]["stddev_ms"] > filters["structural"]["stddev_ms"] > filters["representative"]["stddev_ms"]


def test_un_tour_sous_la_pluie_n_est_pas_un_tour_lent(engine):
    analysis = engine.analyze_race_pace(WET)
    rows = by(analysis.results["drivers"], "driver_id")
    assert rows["drv_a1"]["relative_laps"] == 25 and rows["drv_a1"]["conditions"] == 2
    assert rows["drv_a1"]["relative_pace_pct"] == pytest.approx(-0.5, abs=1.1e-3)
    # a2, seul en gommes pour le sec sur piste mouillée : trois tours très lents, écartés et comptés.
    assert next(item.count for item in analysis.exclusions if item.reason == "slow_outlier") == 1 + 3
    assert any("pneus pluie" in warning for warning in analysis.warnings)


def test_l_ecart_entre_coequipiers_a_son_intervalle(engine):
    pair = by(engine.analyze_race_pace(USUAL).results["teammates"], "constructor_id")["con_b"]
    truth = 100 * (1.001 / 0.999 - 1)
    assert pair["paired_laps"] == 24
    assert pair["delta_pct"]["estimate"] == pytest.approx(truth, abs=1e-3)
    assert pair["delta_pct"]["low"] <= truth + 1e-3 and pair["delta_pct"]["high"] >= truth - 1e-3
    assert pair["delta_pct"]["excludes_zero"]


# --- Relais et gommes -------------------------------------------------------------------------------------------


def test_l_evolution_dans_un_relais_est_mesuree_face_au_peloton(engine):
    stints = by(engine.analyze_stints(USUAL).results["stints"], "driver_id", "stint_number")
    last = stints["drv_a2", 3]
    laps = {lap: value for lap, value in relative(USUAL, "a2").items() if lap > 20}
    slopes = [(laps[b] - laps[a]) / (b - a) for a in laps for b in laps if a < b]
    assert last["relative_trend_pct_per_lap"] == pytest.approx(median(slopes), abs=2e-4)
    # Au tour 25, le tour lent de b1, écarté, déplace la médiane du peloton de 0,1 % : la pente n'en est pas faussée.
    assert last["relative_trend_pct_per_lap"] == pytest.approx(DRIFT, abs=1e-3)
    assert last["early_to_late_pct"] == pytest.approx(0.12, abs=2e-3)  # tours 28 à 30 contre 22 à 24, à 0,02 % par tour
    steady = stints["drv_c1", 1]
    assert steady["early_to_late_pct"] == pytest.approx(0, abs=2e-3)
    assert stints["drv_a2", 2]["change_from_previous_stint_pct"] == pytest.approx(0, abs=2e-3)


def test_un_relais_trop_court_n_a_pas_de_tendance(engine):
    analysis = engine.analyze_stints("evt_20260501", "drv_b1")
    (stint,) = analysis.results["stints"]
    assert stint["relative_laps"] == 9 and stint["early_to_late_pct"] is not None
    wet = by(engine.analyze_stints(WET, "a2").results["stints"], "stint_number")[2]
    assert wet["relative_laps"] == 3 and wet["early_to_late_pct"] is wet["relative_trend_pct_per_lap"] is None


def test_les_gommes_se_comparent_chez_les_memes_pilotes(engine):
    (pair,) = engine.analyze_stints(USUAL).results["compound_pairs"]
    assert (pair["compound_a"], pair["compound_b"], pair["drivers"]) == ("HARD", "MEDIUM", 6)
    # Aucun pilote n'est programmé plus rapide avec une gomme qu'avec l'autre.
    assert pair["delta_pct"] == pytest.approx(0, abs=2e-3)


# --- Stratégies -------------------------------------------------------------------------------------------------


def test_une_strategie_garde_ses_arrets_et_son_contexte(engine):
    analysis = engine.compare_strategies(USUAL)
    rows = by(analysis.results["drivers"], "driver_id")
    assert rows["drv_a2"]["stop_lap"] == [10, 20] and rows["drv_a2"]["neutralised_stops"] == 1
    assert rows["drv_c1"]["stop_lap"] == [15] and rows["drv_c1"]["neutralised_stops"] == 0
    (opposed,) = analysis.results["teammates_with_different_strategies"]
    assert (opposed["driver_a"], opposed["driver_b"]) == ("drv_a1", "drv_a2")
    assert (opposed["a"]["stops"], opposed["b"]["stops"]) == (1, 2)
    assert any("Aucune cause" in warning for warning in analysis.warnings)


def test_l_arrivee_attendue_vient_de_la_droite_de_la_saison(engine):
    finishes = [(grid(event, name), rank) for event in SEASON for rank, name in enumerate(order(event), 1)]
    line = linear_regression([start for start, _ in finishes], [rank for _, rank in finishes])
    analysis = engine.compare_strategies(OPENING)
    expectation = analysis.results["grid_expectation"]
    assert expectation["classified"] == len(finishes)
    assert (expectation["slope"], expectation["intercept"]) == pytest.approx((line.slope, line.intercept), abs=1e-4)
    row = by(analysis.results["drivers"], "driver_id")["drv_b2"]  # parti 5e, arrivé 4e
    assert row["places_vs_expected"] == pytest.approx(line.intercept + 5 * line.slope - 4, abs=6e-3)


def test_le_bilan_de_saison_ecarte_les_courses_mouillees_et_les_non_classes(engine):
    rows = by(engine.compare_strategies(USUAL).results["season_by_stops"], "stops")
    assert {stops: (row["drivers"], row["events"]) for stops, row in rows.items()} == {1: (23, 5), 2: (5, 5)}
    assert rows[2]["with_neutralised_stop_pct"] == 100 and rows[1]["with_neutralised_stop_pct"] == 0


# --- Pilotes et écuries -----------------------------------------------------------------------------------------


def test_deux_pilotes_sur_une_saison(engine):
    analysis = engine.compare_drivers(2026, "a1", "a2")
    results = analysis.results
    race, qualifying = results["head_to_head"]["race"], results["head_to_head"]["qualifying"]
    assert (race["events"], race["a_ahead"], race["b_ahead"], race["sign_probability"]) == (6, 5, 1, 0.219)  # 14/64
    assert (qualifying["a_ahead"], qualifying["b_ahead"], qualifying["sign_probability"]) == (6, 0, 0.031)  # 2/64
    assert results["summary"]["a"]["points"] == 5 * POINTS[0] + POINTS[1]
    assert (results["summary"]["b"]["wins"], results["summary"]["b"]["median_finish"]) == (1, 2)
    assert results["qualifying_delta_pct"]["estimate"] == pytest.approx(0.1)  # 78,078 s contre 78,000 s en Q3
    truth = [paired(event, "a1", "a2") for event in SEASON]
    assert [row["race_pace_delta_pct"] for row in results["events"]] == pytest.approx(truth, abs=6e-4)
    pace = results["race_pace_delta_pct"]
    assert pace["estimate"] == pytest.approx(median(truth), abs=1e-3)
    assert min(truth) - 1e-3 <= pace["low"] <= pace["estimate"] <= pace["high"] <= max(truth) + 1e-3
    assert pace["groups"] == 6 and pace["excludes_zero"]


def test_la_comparaison_est_antisymetrique(engine):
    one, other = (engine.compare_drivers(2026, *pair).results for pair in (("b1", "c1"), ("c1", "b1")))
    for first, second in zip(one["events"], other["events"], strict=True):
        a, b = first["race_pace_delta_pct"], second["race_pace_delta_pct"]
        assert (1 + a / 100) * (1 + b / 100) == pytest.approx(1, abs=2e-5)
    assert one["head_to_head"]["race"]["a_ahead"] == other["head_to_head"]["race"]["b_ahead"]
    assert one["summary"]["a"] == other["summary"]["b"]


def test_un_forfait_et_un_abandon_ne_comptent_pas_dans_le_duel_de_course(engine):
    analysis = engine.compare_drivers(2026, "b1", "c2")
    excluded = {item.reason: item.count for item in analysis.exclusions}
    assert excluded == {"un_seul_des_deux_pilotes_au_depart": 1, "un_pilote_non_classe_hors_duel_de_course": 1}
    assert analysis.observations["events"] == 5
    assert analysis.results["head_to_head"]["race"]["events"] == 4
    assert analysis.warnings[0].startswith("Écuries différentes")


def test_sur_un_seul_grand_prix_l_intervalle_vient_des_tours(engine):
    results = engine.compare_drivers(2026, "a1", "a2", event="2026-06-01").results
    assert results["race_pace_delta_pct"]["low"] is None  # un seul Grand Prix : pas d'intervalle entre courses
    within = results["race_pace_delta_within_event_pct"]
    assert within["estimate"] == pytest.approx(paired(USUAL, "a1", "a2"), abs=1e-3)


def test_une_periode_et_un_circuit_se_choisissent(engine):
    assert engine.compare_drivers(2025, "a1", "a2", until=2026).observations["events"] == 7
    assert engine.compare_drivers(2025, "a1", "a2", circuit="Ville").observations["events"] == 1


def test_les_coequipiers_d_une_ecurie(engine):
    analysis = engine.compare_teammates(2026, "a")
    (pair,) = analysis.results["pairs"]
    assert pair["head_to_head"] == engine.compare_drivers(2026, "a1", "a2").results["head_to_head"]
    assert not any("Écuries différentes" in warning for warning in analysis.warnings)


def test_un_pilote_d_une_saison_a_l_autre(engine):
    analysis = engine.compare_driver_seasons("a1", [2025, 2026])
    first, second = analysis.results["seasons"]
    assert (first["common_points"], second["common_points"]) == (25, 143)
    assert second["common_points_per_start"] == pytest.approx(143 / 6, abs=5e-3)
    (change,) = analysis.results["changes"]
    # Une seule course en 2025 : l'estimation sort sans intervalle.
    assert change["relative_pace_pct"]["low"] is change["relative_pace_pct"]["excludes_zero"] is None
    assert "Saison 2026 en cours : 6 courses sur 7." in analysis.warnings
    assert "Aucune course du pilote en 2024." in engine.compare_driver_seasons("a1", [2024, 2025]).warnings


def test_deux_ecuries_sont_comparees_par_leur_meilleure_voiture(engine):
    results = engine.compare_constructors("a", "b", [2026]).results
    truth = [
        min(median(relative(event, d).values()) for d in ("b1", "b2") if relative(event, d))
        - min(median(relative(event, d).values()) for d in ("a1", "a2")) for event in SEASON
    ]  # fmt: skip
    assert results["best_car_gap"]["relative_pace_pct"]["estimate"] == pytest.approx(median(truth), abs=2e-3)
    shares = by(results["seasons"], "constructor_id")
    total = sum(sum(POINTS[: len(order(event))]) for event in SEASON)
    assert shares["con_a"]["common_points_share_pct"] == pytest.approx(100 * 43 * 6 / total, abs=5e-3)


# --- Circuit, saison, historique --------------------------------------------------------------------------------


def test_le_profil_d_un_circuit_edition_par_edition(engine):
    editions = by(engine.analyze_circuit("Ville").results["editions"], "event_id")
    assert QUALIFYING_ONLY not in editions and len(editions) == 7
    assert editions[USUAL]["grid_finish_correlation"] == 1
    assert editions[OPENING]["grid_finish_correlation"] == pytest.approx(1 - 6 * 4 / (6 * 35), abs=1e-3)
    assert editions[USUAL]["neutralised_laps_pct"] == pytest.approx(100 * 2 / 30, abs=0.05)
    assert (editions[USUAL]["green_stops"], editions[USUAL]["median_pit_lane_ms"]) == (6, 22_000)


def test_la_saison_relie_qualifications_et_arrivee_par_des_rangs(engine):
    analysis = engine.analyze_season(2026)
    links = by(analysis.results["qualifying_to_finish"], "event_id")
    assert links[USUAL]["spearman"] == 1
    assert links[OPENING]["spearman"] == pytest.approx(1 - 6 * 2 / (6 * 35), abs=1e-3)
    assert analysis.results["coverage"] == {
        "season": 2026, "races_planned": 7, "races_known": 6, "events_detailed": 6,
    }  # fmt: skip


def test_l_historique_reunit_les_saisons(engine):
    results = engine.analyze_history().results
    trajectory = by(results["drivers"], "driver_id")["drv_a1"]["seasons"]
    assert [row["season"] for row in trajectory] == [2025, 2026]
    assert trajectory[1]["median_relative_pace_pct"] == pytest.approx(
        median(median(relative(event, "a1").values()) for event in SEASON), abs=1e-3
    )
    with pytest.raises(NoData, match="2019"):
        engine.analyze_history([2019, 2025])


# --- Enveloppe commune ------------------------------------------------------------------------------------------

CALLS = {
    "drivers": {"season": "2026", "driver_a": "a1", "driver_b": "b1"},
    "teammates": {"season": "2026", "constructor": "a"},
    "driver-seasons": {"driver": "a1", "seasons": "2025-2026"},
    "constructors": {"constructor_a": "a", "constructor_b": "b", "seasons": "2025,2026"},
    "laps": {"event": USUAL, "session": "R", "driver_a": "a1", "driver_b": "b1", "lap_a": "5", "lap_b": "7"},
    "race-pace": {"event": USUAL}, "stints": {"event": USUAL}, "strategies": {"event": USUAL},
    "circuit": {"circuit": "x"}, "season": {"season": "2026"}, "history": {},
}  # fmt: skip


@pytest.mark.parametrize("name", ANALYSES)
def test_toute_analyse_porte_son_unite_sa_source_et_sa_methode(engine, name):
    analysis = run_analysis(engine, name, CALLS[name])
    assert analysis.units == units_of(analysis.results) and analysis.units
    assert analysis.method and analysis.observations and analysis.calculation_version and analysis.parameters
    assert {source.provider for source in analysis.sources} >= {"openf1" if name in ("laps", "stints") else "jolpica"}
    json.loads(analysis.model_dump_json())


def test_deux_calculs_donnent_exactement_le_meme_resultat(settings, engine):
    with PerformanceEngine.open(settings) as other:
        for name, options in CALLS.items():
            assert run_analysis(engine, name, options) == run_analysis(other, name, options), name


def test_un_nombre_sans_unite_ne_sort_pas():
    with pytest.raises(KeyError, match="mystere"):
        units_of({"drivers": [{"mystere": 3}]})


def test_deux_tours_sans_telemetrie_gardent_leurs_secteurs(engine):
    analysis = run_analysis(engine, "laps", CALLS["laps"])
    results = analysis.results
    gap = lap_time(USUAL, "b1", 7) - lap_time(USUAL, "a1", 5)
    assert results["lap_time_delta_ms"] == gap == sum(row["delta_ms"] for row in results["sectors"])
    assert results["telemetry"] is None
    assert any("Pas d'écart progressif" in warning for warning in analysis.warnings)


@pytest.mark.parametrize(
    ("name", "options", "error"),
    [
        ("drivers", {"season": "2026", "driver_a": "a1", "driver_b": "zz"}, UnknownSubject),
        ("drivers", {"season": "2026", "driver_a": "a1", "driver_b": "a1"}, UnknownSubject),
        ("drivers", {"season": "2026", "driver_a": "a1"}, UnknownSubject),
        ("drivers", {"season": "vingt", "driver_a": "a1", "driver_b": "a2"}, UnknownSubject),
        ("drivers", {"season": "2024", "driver_a": "a1", "driver_b": "a2"}, NoData),
        ("teammates", {"season": "2024", "constructor": "a"}, NoData),
        ("laps", CALLS["laps"] | {"lap_a": "99"}, UnknownSubject),
        ("laps", CALLS["laps"] | {"driver_b": "a1", "lap_b": "5"}, UnknownSubject),
        ("race-pace", {"event": QUALIFYING_ONLY}, NoData),
        ("stints", {"event": "evt_20260401", "driver": "c2"}, NoData),
        ("season", {"season": "2020"}, NoData),
        ("circuit", {"circuit": "nulle part"}, UnknownSubject),
    ],
)
def test_un_sujet_inconnu_ou_sans_donnees_est_refuse(engine, name, options, error):
    with pytest.raises(error):
        run_analysis(engine, name, options)


def test_sans_base_gold_le_moteur_le_dit(tmp_path):
    with pytest.raises(NoData, match="collecte"):
        PerformanceEngine.open(_settings(tmp_path))
