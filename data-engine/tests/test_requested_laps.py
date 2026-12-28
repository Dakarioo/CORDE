"""Télémétrie de tours choisis, exports de comparaison et reprise d'historique par lot, sur la chaîne complète."""

import json
from datetime import date, timedelta
from itertools import pairwise

import httpx
import polars as pl
import pytest
from conftest import EVENT, RACE_DATE, FakeProviders, Workshop, _settings

from corde.analytics.clock import Track, coordinate_delta
from corde.analytics.gold import connect
from corde.ingestion.event import UnknownEvent
from corde.ingestion.refresh import Due
from corde.models.publication import FILE_KINDS
from corde.performance import PerformanceEngine
from corde.storage.lake import Lake
from corde.transformations.parsing import instant
from corde.web_exports.performance import PerformanceExporter

LAP = 20
RACE, QUALIFYING = f"{EVENT}_R", f"{EVENT}_Q"
KEYS = ["session_id", "driver_id", "lap_number"]


class RaceTelemetry(FakeProviders):
    """Rejoue en course, au tour 20, la télémétrie réelle de qualifications : seules les dates sont transposées."""

    def __call__(self, request):
        name = self._name(request)
        if not name.startswith(("openf1-car_data-R", "openf1-location-R")):
            return super().__call__(request)
        self.calls.append(name)
        source = httpx.Request("GET", str(request.url).replace("11436", "11432"))
        rows = FakeProviders().__call__(source).json()
        margin = timedelta(seconds=2)
        start, first = instant(request.url.params["date>"]) + margin, instant(rows[0]["date"]) + margin
        scale = (instant(request.url.params["date<"]) - start - margin) / (instant(rows[-1]["date"]) - first - margin)
        for row in rows:
            row["date"] = (start + (instant(row["date"]) - first) * scale).isoformat()
        return httpx.Response(200, json=rows)


@pytest.fixture
def race(workshop):
    workshop.providers = RaceTelemetry()
    workshop.engine().ingest(RACE_DATE, ["R"], laps=[("R", "ANT", LAP), ("R", "RUS", LAP)])
    workshop.engine().build()
    return workshop


def read(workshop, sql):
    connection = connect(workshop.settings.gold_path, read_only=True)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


# --- Tours demandés ---------------------------------------------------------------------------------------------


def test_un_tour_de_course_demande_s_ajoute_sans_toucher_aux_qualifications(race, built):
    laps = "SELECT session_id, driver_id, lap_number, is_requested FROM silver.telemetry_lap ORDER BY ALL"
    before, after = read(built, laps), read(race, laps)
    assert [row for row in after if row not in before] == [
        (RACE, "drv_antonelli", LAP, True), (RACE, "drv_russell", LAP, True),
    ]  # fmt: skip
    assert set(before) <= set(after)
    count = "SELECT count(*), count(DISTINCT (session_id, driver_id, lap_number, sample)) FROM fact_telemetry_sample"
    assert len(set(read(race, count)[0])) == 1


def test_un_tour_demande_est_conserve_sans_doublon_ni_nouvelle_requete(race):
    samples = "SELECT count(*) FROM silver.telemetry_car"
    before = read(race, samples)
    race.providers.calls.clear()
    race.run()
    assert not any("-R-" in name for name in race.providers.calls)
    assert read(race, samples) == before


def test_deux_tours_de_course_se_comparent_comme_deux_tours_de_qualifications(race):
    with PerformanceEngine.open(race.settings) as engine:
        analysis = engine.compare_laps(RACE_DATE, "R", "ANT", "RUS", LAP, LAP)
        delta = analysis.results["telemetry"]["series"]["delta_ms"]
        assert (delta[0], delta[-1]) == (0, analysis.results["lap_time_delta_ms"])
        with_missing = engine.compare_laps(RACE_DATE, "R", "ANT", "RUS", LAP, LAP + 1)
    assert with_missing.results["telemetry"] is None
    assert any("drv_russell non chargée" in warning for warning in with_missing.warnings)


def test_un_secteur_trop_court_retire_sa_portee_a_l_ecart_progressif(workshop):
    """Tour d'Albon, Silverstone 2024 : vitesse et coordonnées figées ensemble, secteur 2 estimé 7,5 % trop court."""
    engine, lake = workshop.engine(), Lake(workshop.settings.silver_dir)
    pole = (
        (pl.col("session_id") == QUALIFYING) & (pl.col("driver_id") == "drv_antonelli") & (pl.col("lap_number") == 19)
    )
    for table in ("lap", "telemetry_lap", "telemetry_car", "telemetry_position"):
        frame = lake.read(table, season=2026, event=EVENT)
        copies = [
            frame.filter(pole).with_columns(pl.lit(number, dtype=frame.schema["lap_number"]).alias("lap_number"))
            for number in (90, 91)
        ]
        if table == "telemetry_car":  # le tour 91 perd un cinquième de sa vitesse pendant les vingt premières secondes
            early = pl.col("recorded_at") < pl.col("recorded_at").min() + timedelta(seconds=20)
            speed = pl.when(early).then(pl.col("speed_kmh") * 4 // 5).otherwise(pl.col("speed_kmh"))
            copies[1] = copies[1].with_columns(speed.cast(frame.schema["speed_kmh"]).alias("speed_kmh"))
        lake.write(table, pl.concat([frame, *copies]), season=2026, event=EVENT)
    assert engine.check(EVENT).status_of("telemetry_sector_length") == "not_tested"  # deux tours : aucune médiane
    engine.build()
    odd = "SELECT driver_id, lap_number, sector FROM mart_telemetry_sector WHERE NOT is_consistent"
    assert read(workshop, odd) == [("drv_antonelli", 91, 1)]
    assert engine.check(EVENT).status_of("telemetry_sector_length") == "warn"
    with PerformanceEngine.open(workshop.settings) as performance:
        damaged = performance.compare_laps(RACE_DATE, "Q", "ANT", "RUS", 91)
        sound = performance.compare_laps(RACE_DATE, "Q", "ANT", "RUS", 90)
    assert {row["exceeds_uncertainty"] for row in damaged.results["telemetry"]["extremes"]} == {None}
    assert any("secteur 1 du tour 91 de drv_antonelli" in warning for warning in damaged.warnings)
    assert None not in {row["exceeds_uncertainty"] for row in sound.results["telemetry"]["extremes"]}
    paths = dict.fromkeys(
        [("drv_antonelli", 19), ("drv_antonelli", 90), ("drv_antonelli", 91), ("drv_russell", 16)], ""
    )
    with PerformanceExporter.open(workshop.settings) as exporter:
        index = exporter.event_files(2026, EVENT, "Q", paths)["telemetry/index.json"]
    assert {row.lap for row in index.laps if not row.is_distance_consistent} == {91}


def test_les_traces_demandes_sont_publies_a_cote_des_autres(race):
    manifest = race.engine().publish([EVENT]).manifest
    folder = race.engine().releases.current_folder() / "v1" / f"seasons/2026/{EVENT}"
    index = json.loads((folder / "R/telemetry/index.json").read_bytes())
    assert [lap["path"] for lap in index["laps"]] and all(lap["is_requested"] for lap in index["laps"])
    for lap in index["laps"]:
        trace = json.loads((folder / lap["path"]).read_bytes())
        assert (trace["session"], trace["lap"], trace["driver_id"]) == ("R", LAP, lap["driver_id"])
    paths = {entry.path.removeprefix(f"seasons/2026/{EVENT}/") for entry in manifest.files}
    assert {"R/telemetry/drv_antonelli-20.json", "Q/telemetry/drv_antonelli.json"} <= paths


def test_un_tour_inexistant_est_refuse_avant_toute_requete(workshop):
    with pytest.raises(UnknownEvent, match="tour 99"):
        workshop.engine().ingest(RACE_DATE, ["R"], laps=[("R", "ANT", 99)])
    assert not any("car_data" in name for name in workshop.providers.calls)


# --- Comparaison de deux tours réels ----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def engine(built):
    with PerformanceEngine.open(built.settings) as found:
        yield found


def test_l_ecart_progressif_reel_passe_par_les_secteurs_chronometres(engine):
    results = engine.compare_laps(RACE_DATE, "Q", "ANT", "RUS").results
    series = results["telemetry"]["series"]
    # Antonelli 1:24.073, Russell 1:24.160 : temps officiels du 05/12/2026, secteurs −2, −1 et +90 ms.
    assert (results["lap_time_delta_ms"], [row["delta_ms"] for row in results["sectors"]]) == (87, [-2, -1, 90])
    assert (series["delta_ms"][0], series["delta_ms"][-1]) == (0, 87)
    line = results["laps"][0]["lap_time_ms"] - results["sectors"][2]["a_ms"]  # fin du secteur 2, tour d'Antonelli
    index = min(range(len(series["position"])), key=lambda i: abs(series["a"]["elapsed_ms"][i] - line))
    assert series["delta_ms"][index] == pytest.approx(-3, abs=25)


def test_l_ecart_reel_est_confirme_par_les_seules_coordonnees(built, engine):
    """Second calcul, sans vitesse ni intégration : instants de passage de B aux points où se trouvait A."""
    tracks = [
        Track(*map(list, zip(*read(built, f"""SELECT epoch_ms(p.recorded_at) - epoch_ms(l.started_at), p.x, p.y
            FROM silver.telemetry_position p JOIN fact_lap l USING (session_id, driver_id, lap_number)
            WHERE session_id = '{EVENT}_Q' AND driver_id = '{driver}' ORDER BY 1"""), strict=True)))
        for driver in ("drv_antonelli", "drv_russell")
    ]  # fmt: skip
    telemetry = engine.compare_laps(RACE_DATE, "Q", "ANT", "RUS").results["telemetry"]
    series, uncertainty = telemetry["series"], telemetry["uncertainty"]
    measured = coordinate_delta(*tracks, series["a"]["elapsed_ms"])
    gaps = sorted(
        abs(a - b) for a, b in zip(measured, series["delta_ms"], strict=True) if a is not None and b is not None
    )
    assert len(gaps) > 250
    assert gaps[len(gaps) // 2] == pytest.approx(uncertainty["coordinate_gap_median_ms"], abs=2)
    assert gaps[int(0.9 * len(gaps))] <= uncertainty["coordinate_gap_p90_ms"] + 5
    # La méthode se trompe de quelques mètres partout, donc de plus de millisecondes là où la voiture est lente.
    known = [
        (abs(a - b), min(va, vb))
        for a, b, va, vb in zip(
            measured, series["delta_ms"], series["a"]["speed_kmh"], series["b"]["speed_kmh"], strict=True
        )
        if None not in (a, b)
    ]
    metres = sorted(gap * speed / 3600 for gap, speed in known)
    assert metres[int(0.9 * len(metres))] == pytest.approx(uncertainty["coordinate_gap_p90_m"], abs=0.3)
    for extreme in telemetry["extremes"]:
        index = min(range(len(series["position"])), key=lambda i: abs(series["position"][i] - extreme["position"]))
        speed = min(series["a"]["speed_kmh"][index], series["b"]["speed_kmh"][index])
        assert extreme["uncertainty_ms"] == pytest.approx(uncertainty["coordinate_gap_p90_m"] * 3600 / speed, abs=3)
        assert extreme["exceeds_uncertainty"] == (abs(extreme["delta_ms"]) > extreme["uncertainty_ms"])


def test_deux_horloges_non_verifiables_sont_annoncees(engine):
    analysis = engine.compare_laps(RACE_DATE, "Q", "ANT", "RUS")
    assert analysis.results["telemetry"]["clocks"] == [None, None]  # deux tours : pas de consensus possible
    assert any("Horloge non vérifiée" in warning for warning in analysis.warnings)


def test_les_freinages_viennent_des_mesures_de_pedale(built, engine):
    samples = read(built, f"""SELECT at_ms, brake_pct, speed_kmh FROM fact_telemetry_sample
        WHERE session_id = '{EVENT}_Q' AND driver_id = 'drv_antonelli' ORDER BY at_ms""")  # fmt: skip
    zones = engine.compare_laps(RACE_DATE, "Q", "ANT", "RUS").results["telemetry"]["profiles"][0]["braking_zones"]
    for zone in zones:
        inside = [row for row in samples if zone["start_ms"] <= round(row[0]) < zone["start_ms"] + zone["duration_ms"]]
        before = [row for row in samples if round(row[0]) < zone["start_ms"]]
        assert inside[0][1] > 0 and before[-1][1] == 0
        assert zone["onset_uncertainty_ms"] == pytest.approx(inside[0][0] - before[-1][0], abs=1)
        assert zone["min_speed_kmh"] <= min(row[2] for row in inside) + 1
    assert all(first["start_ms"] + first["duration_ms"] <= second["start_ms"] for first, second in pairwise(zones))


# --- Exports ----------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def site(built):
    folder = built.engine().releases.current_folder() / "v1"
    return {path.relative_to(folder).as_posix(): json.loads(path.read_bytes()) for path in folder.rglob("*.json")}


def test_les_exports_de_comparaison_sont_ceux_du_moteur(site, engine):
    folder = f"seasons/2026/{EVENT}"
    pace, analysis = site[f"{folder}/R/pace.json"], engine.analyze_race_pace(RACE_DATE)
    assert [row["relative_pace_pct"] for row in pace["drivers"]] == [
        row["relative_pace_pct"] for row in analysis.results["drivers"]
    ]
    assert pace["calculation_version"] == analysis.calculation_version and pace["method"] == analysis.method
    assert sum(row["count"] for row in pace["excluded_laps"]) == sum(item.count for item in analysis.exclusions)
    trends = site["history/trends.json"]
    assert trends["seasons"] == [2025, 2026] and trends["drivers"] and trends["constructors"]
    for path in site.keys() - {"manifest.json"}:
        FILE_KINDS[site[path]["kind"]].model_validate(site[path])


def test_un_visiteur_peut_recalculer_un_duel_a_partir_des_donnees_atomiques(site, engine):
    """Aucun fichier par paire de pilotes : les colonnes de saison suffisent."""
    season = site["seasons/2026/performance.json"]
    a, b = (next(row for row in season["drivers"] if row["driver_id"] == f"drv_{d}") for d in ("antonelli", "russell"))
    both = [
        (x, y) for x, y, *outcomes in zip(a["rank"], b["rank"], a["outcome"], b["outcome"], strict=True)
        if outcomes == ["classified"] * 2
    ]  # fmt: skip
    race = engine.compare_drivers(2026, "ANT", "RUS").results["head_to_head"]["race"]
    assert (sum(x < y for x, y in both), sum(x > y for x, y in both)) == (race["a_ahead"], race["b_ahead"])


def _at(trace, position):
    """Instant de passage lu dans un tracé réduit, comme le ferait une page."""
    for (left, right), (start, end) in zip(pairwise(trace["position"]), pairwise(trace["at_ms"]), strict=True):
        if left <= position <= right:
            return start + (position - left) / (right - left) * (end - start) if right > left else start
    raise AssertionError(position)


def test_l_ecart_se_relit_dans_les_traces_reduits_a_l_erreur_annoncee(site, engine):
    a, b = (site[f"seasons/2026/{EVENT}/Q/telemetry/drv_{name}.json"] for name in ("antonelli", "russell"))
    telemetry = engine.compare_laps(RACE_DATE, "Q", "ANT", "RUS").results["telemetry"]
    series = telemetry["series"]
    allowed = a["reduction"]["max_time_error_ms"] + b["reduction"]["max_time_error_ms"]
    worst = max(
        abs(_at(b, position) - _at(a, position) - delta)
        for position, delta in zip(series["position"], series["delta_ms"], strict=True) if delta is not None
    )  # fmt: skip
    # Le moteur interpole la vitesse, un lecteur interpole le temps : quelques millisecondes en plus de la réduction.
    assert worst <= allowed + 12
    # Ce que la réduction ajoute reste sous l'incertitude de la méthode elle-même.
    assert allowed < telemetry["uncertainty"]["coordinate_gap_p90_ms"]


# --- Reprise d'historique ---------------------------------------------------------------------------------------


def test_un_lot_isole_les_echecs_et_construit_une_seule_fois(tmp_path, built, monkeypatch):
    workshop = Workshop(_settings(tmp_path), FakeProviders())
    engine = workshop.engine()
    data = engine.pipeline.load_season(2026)
    built_times = []
    original = engine.build
    monkeypatch.setattr(engine, "build", lambda: (built_times.append(1), original())[1])
    done = engine.backfill(data, [Due("evt_20261004", date(2026, 10, 4), "missing"), Due(EVENT, RACE_DATE, "missing")])
    assert built_times == [1]
    assert [item.event_id for item in done.results[0].manifest.partitions] == [EVENT]
    assert len(done.failures) == 1 and done.failures[0].startswith("evt_20261004")
    # Même contenu, octet pour octet, que le Grand Prix collecté et publié seul.
    alone, together = (
        {item.path: item.sha256 for item in manifest.files if EVENT in item.path}
        for manifest in (built.engine().releases.current(), done.results[0].manifest)
    )
    assert alone == together and alone


def test_un_grand_prix_refuse_par_les_controles_n_est_pas_publie(tmp_path):
    workshop = Workshop(_settings(tmp_path), FakeProviders())
    workshop.providers.alter["openf1-laps-R"] = lambda laps: [
        lap | {"lap_duration": lap["lap_duration"] and lap["lap_duration"] + 1} for lap in laps
    ]
    engine = workshop.engine()
    done = engine.backfill(engine.pipeline.load_season(2026), [Due(EVENT, RACE_DATE, "missing")])
    assert len(done.failures) == 1 and "QualityBlocked" in done.failures[0]
    assert not any(result.manifest.partitions for result in done.results)


def test_la_couverture_dit_ce_qui_manque_et_ce_que_cela_couterait(workshop):
    report = workshop.engine().coverage()
    season = next(row for row in report["seasons"] if row["season"] == 2026)
    assert (season["sessions_loaded"], season["events_published"], season["telemetry_laps"]) == (2, 1, 2)
    assert EVENT not in season["missing"]
    assert season["races_finished"] == len(season["missing"]) + len(season["unavailable"]) + 1
    total = sum(len(row["missing"]) for row in report["seasons"])
    assert report["remaining"]["events"] == total
    assert report["remaining"]["requests"] == round(total * report["measured_cost"]["requests_per_event"])


def test_une_partition_ecrite_avant_la_phase_03_se_relit(workshop):
    """`is_requested` n'existait pas : une ancienne partition n'a simplement aucun tour demandé."""
    path = next(workshop.settings.silver_dir.glob("telemetry_lap/**/data.parquet"))
    pl.read_parquet(path).drop("is_requested").write_parquet(path)
    workshop.engine().ingest(RACE_DATE, ["Q", "R"], ["ANT", "RUS"])
    assert pl.read_parquet(path)["is_requested"].to_list() == [False] * 5
