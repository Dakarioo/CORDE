"""Un contrôle qui ne peut pas échouer ne prouve rien : chaque défaut injecté doit être vu par le bon contrôle."""

import polars as pl
import pytest
from conftest import EVENT

from corde.models.silver import TABLES
from corde.storage.lake import Lake

ANTONELLI = pl.col("driver_id") == "drv_antonelli"
RACE = pl.col("session_id") == f"{EVENT}_R"


def patch(column, value, where):
    return lambda frame: frame.with_columns(
        pl.when(where).then(value).otherwise(pl.col(column)).cast(frame.schema[column]).alias(column)
    )


FROZEN = {"speed_kmh": 189, "engine_rpm": 10_400, "throttle_pct": 60, "brake_pct": 0, "gear": 5}
LAP_20 = ANTONELLI & RACE & (pl.col("lap_number") == 20)
DEFECTS = {
    "unique_lap": ("lap", lambda f: pl.concat([f, f.filter(LAP_20)])),
    "required_race_result": ("race_result", patch("status", None, ANTONELLI)),
    "reference_lap_driver": ("lap", patch("driver_id", pl.lit("drv_inconnu"), LAP_20)),
    "telemetry_frozen": (
        "telemetry_car",
        lambda f: f.with_columns(
            pl.when(ANTONELLI & pl.col("recorded_at").rank().over("driver_id").is_between(100, 120))
            .then(pl.lit(value))
            .otherwise(pl.col(name))
            .cast(f.schema[name])
            .alias(name)
            for name, value in FROZEN.items()
        ),
    ),
    "bounds_telemetry_car": ("telemetry_car", patch("speed_kmh", 912, ANTONELLI)),
    "explained_lap": ("lap", patch("lap_time_ms", None, LAP_20)),
    "lap_sequence": ("lap", lambda f: f.filter(~LAP_20)),
    "lap_window": ("lap", patch("started_at", pl.col("started_at").dt.offset_by("4h"), RACE)),
    "sector_sum": ("lap", patch("sector1_ms", pl.col("sector1_ms") + 50, LAP_20)),
    "official_laps": ("race_result", patch("laps", 50, pl.lit(True))),
    "lap_time_reference": ("lap_reference", patch("lap_time_ms", pl.col("lap_time_ms") + 5, pl.lit(True))),
    "result_reference": ("result_reference", patch("position", 1, pl.lit(True))),
    "points_reference": ("race_result", patch("points", pl.col("points") + 1, ANTONELLI)),
    "qualifying_best": ("lap", patch("is_deleted", False, pl.lit(True))),
    "fastest_lap": ("race_result", patch("fastest_lap_ms", pl.col("fastest_lap_ms") + 1, pl.lit(True))),
    "corrected_laps": ("lap", patch("correction", pl.lit("renumbered"), LAP_20)),
    "deletions_read": (
        "race_control",
        patch("message", pl.lit("CAR 12 (ANT) TIME 1:24.940 WILL BE REINSTATED"), pl.col("message_number") == 1),
    ),
    "session_complete": ("weather", lambda f: f.filter(~RACE)),
    "qualifying_listed": ("qualifying_result", lambda f: f.filter(~ANTONELLI)),
    "outcome_reference": ("result_reference", patch("outcome", pl.lit("dsq"), ANTONELLI)),
    "classification_order": ("race_result", patch("total_time_ms", pl.col("total_time_ms") + 900_000, ANTONELLI)),
    "season_reference": ("race_result", patch("grid", 19, ANTONELLI)),
    "stint_continuity": ("stint", patch("first_lap", pl.col("first_lap") + 1, ANTONELLI & RACE)),
    "pit_lane_reference": ("pit_stop", patch("pit_lane_ms", pl.col("pit_lane_ms") - 100, ANTONELLI)),
}
SEASON_DEFECTS = {
    "unique_season_result": ("season_result", lambda f: pl.concat([f, f[:1]])),
    "reference_season_result_event": ("season_result", patch("event_id", pl.lit("evt_20260101"), ANTONELLI)),
    "bounds_driver_standing": ("driver_standing", patch("points", -5.0, ANTONELLI)),
    "season_points": ("season_result", patch("points", pl.col("points") + 1, ANTONELLI)),
    "season_wins": ("driver_standing", patch("wins", pl.col("wins") + 1, ANTONELLI)),
    "season_coverage": ("season_result", lambda f: f.filter(pl.col("event_id") != "evt_20260705")),
    "season_positions": ("season_result", patch("position", 1, pl.lit(True))),
    "season_qualifying_ranks": ("season_qualifying", patch("position", 1, pl.lit(True))),
    "season_order": ("driver_standing", patch("points", 0.0, ANTONELLI)),
}


@pytest.mark.parametrize("check_id", DEFECTS)
def test_le_defaut_injecte_est_detecte(workshop, check_id):
    table, damage = DEFECTS[check_id]
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    assert engine.check(EVENT).status_of(check_id) == "pass"
    frame = lake.read(table, season=2026, event=EVENT)
    lake.write(table, damage(frame), season=2026, event=EVENT)
    engine.build()
    report = engine.check(EVENT)
    assert report.status_of(check_id) in ("fail", "warn")
    assert any(item.id == check_id and item.sample for item in report.results)


@pytest.mark.parametrize("check_id", SEASON_DEFECTS)
def test_le_defaut_injecte_dans_une_saison_est_detecte(workshop, check_id):
    table, damage = SEASON_DEFECTS[check_id]
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    assert engine.check("season_2026").status_of(check_id) == "pass"
    lake.write(table, damage(lake.read(table, season=2026)), season=2026)
    engine.build()
    assert engine.check("season_2026").status_of(check_id) in ("fail", "warn")


def test_la_completude_ne_compte_que_les_valeurs_attendues(workshop):
    """Bottas, éliminé en Q1, n'a pas de temps en Q2 : cette case vide n'est pas un manque."""
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    before = engine.check(EVENT).completeness_pct
    assert 90 < before < 100
    missing = lake.read("missing_value", season=2026, event=EVENT)
    excused = missing.with_columns(pl.lit("not_applicable").alias("reason"))
    lake.write("missing_value", excused, season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).completeness_pct == 100


def test_un_tour_sans_temps_mais_suivi_d_un_autre_est_bien_termine(workshop):
    """Monaco 2024 : drapeau rouge au premier tour. OpenF1 liste les 78 tours du vainqueur, le premier sans temps."""
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    laps = lake.read("lap", season=2026, event=EVENT)
    lake.write("lap", patch("lap_time_ms", None, RACE & (pl.col("lap_number") == 1))(laps), season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).status_of("official_laps") == "pass"
    lake.write("lap", laps.filter(~(RACE & (pl.col("lap_number") == 1))), season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).status_of("official_laps") == "fail"  # un tour absent reste un tour perdu


@pytest.mark.parametrize(("points", "status"), [(0.0, "pass"), (3.0, "fail")])
def test_des_points_oublies_par_openf1_alertent_sans_bloquer(workshop, points, status):
    """Austin 2023 : OpenF1 donne 0 point du 2e au 10e, contre son classement. Des points faux bloquent toujours."""
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    reference = lake.read("result_reference", season=2026, event=EVENT)
    scorers = RACE & pl.col("position").is_between(2, 10)
    lake.write("result_reference", patch("points", points, scorers)(reference), season=2026, event=EVENT)
    engine.build()
    report = engine.check(EVENT)
    assert (report.status_of("result_reference"), report.status_of("points_reference")) == (status, "warn")


def test_un_forfait_annonce_avant_la_course_ne_manque_pas_aux_engages(workshop):
    """Singapour 2023 : Stroll, accidenté en qualifications, est au classement sans être dans la séance de course."""
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    entries, results = (lake.read(table, season=2026, event=EVENT) for table in ("entry", "race_result"))
    lake.write("entry", entries.filter(~(ANTONELLI & RACE)), season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).status_of("session_complete") == "fail"
    lake.write("race_result", patch("position_text", pl.lit("W"), ANTONELLI)(results), season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).status_of("session_complete") == "pass"


def test_un_temps_de_stand_tronque_au_dixieme_n_est_pas_une_anomalie(workshop):
    """OpenF1 donne 21 200 ms pour 21 258 sur un quart des arrêts chargés : c'est sa précision, pas une erreur."""
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    stops = lake.read("pit_stop", season=2026, event=EVENT)
    lake.write("pit_stop", stops.with_columns(pl.col("pit_lane_ms") // 100 * 100), season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).status_of("pit_lane_reference") == "pass"


def test_un_controle_sans_donnees_n_est_pas_un_succes(workshop):
    lake, engine = Lake(workshop.settings.silver_dir), workshop.engine()
    lake.write("telemetry_car", pl.DataFrame(schema=TABLES["telemetry_car"].schema), season=2026, event=EVENT)
    engine.build()
    assert engine.check(EVENT).status_of("telemetry_gap") == "not_tested"


def test_les_donnees_reelles_passent_tous_les_controles_bloquants(built):
    assert built.engine().check(EVENT).blocking == []
