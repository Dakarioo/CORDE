"""De l'API à la publication, sur de vraies réponses d'Abu Dhabi 2026 réduites à cinq pilotes."""

import json
from datetime import timedelta

import httpx
import polars as pl
import pytest
from conftest import EVENT, RACE_DATE

from corde.analytics.gold import connect
from corde.connectors.http import AccessRestricted, SourceUnavailable
from corde.engine import QualityBlocked
from corde.ingestion.refresh import CORRECTED, Due
from corde.models.publication import EventFile, LapsFile, QualifyingFile, RaceFile, SectorsFile, TelemetryFile
from corde.performance import PerformanceEngine


def load(workshop, model, path):
    folder = workshop.engine().releases.current_folder()
    return model.model_validate_json((folder / "v1" / "seasons" / "2026" / EVENT / path).read_bytes())


def query(workshop, sql):
    with connect(workshop.settings.gold_path, read_only=True) as gold:
        return gold.execute(sql).fetchall()


# --- Exactitude : les valeurs attendues viennent des classements officiels de la FIA -------------------


def test_les_meilleurs_tours_recalcules_sont_les_temps_officiels(built):
    rows = query(
        built, "SELECT driver_id, phase, recomputed_ms, fastest_including_deleted_ms FROM mart_qualifying ORDER BY ALL"
    )
    best = {(driver, phase): (valid, raw) for driver, phase, valid, raw in rows}
    assert best["drv_antonelli", 1] == (85_142, 84_940)  # 1:24.940 annulé, 1:25.142 officiel
    assert best["drv_antonelli", 3][0] == 84_073
    assert best["drv_russell", 3][0] == 84_160
    assert best["drv_hulkenberg", 2] == (85_210, 85_196)


def test_les_resultats_publies_sont_les_resultats_officiels(built):
    results = {row.driver_id: row for row in load(built, RaceFile, "R/results.json").results}
    assert (results["drv_antonelli"].position, results["drv_antonelli"].total_time_ms) == (3, 5_258_950)
    assert (results["drv_russell"].grid, results["drv_russell"].points) == (3, 12)
    assert results["drv_bottas"].finish == "R"
    assert results["drv_bottas"].total_time_ms is None


def test_la_penalite_de_norris_se_deduit_des_temps(built):
    rows = dict(query(built, "SELECT driver_id, implied_time_penalty_ms FROM mart_weekend"))
    assert rows == {
        "drv_norris": 5000, "drv_antonelli": 0, "drv_russell": 0, "drv_hulkenberg": 0, "drv_bottas": None,
    }  # fmt: skip


def test_un_temps_vide_dit_pourquoi_il_est_vide(built):
    rows = {row.driver_id: row for row in load(built, QualifyingFile, "Q/results.json").results}
    assert rows["drv_bottas"].missing == {"q2": "not_applicable", "q3": "not_applicable"}
    assert rows["drv_antonelli"].missing == {}


def test_le_rythme_exclut_les_tours_non_representatifs(built):
    laps = {driver.driver_id: driver for driver in load(built, LapsFile, "R/laps.json").drivers}["drv_antonelli"]
    reasons = dict(zip(laps.lap, laps.pace_exclusion, strict=True))
    assert reasons[1] == "first_lap"
    assert reasons[2] == "neutralised"  # voiture de sécurité virtuelle
    assert (reasons[15], reasons[16]) == ("in_lap", "out_lap")
    assert reasons[20] is None
    assert laps.time_ms[1] > laps.time_ms[19]


def test_la_telemetrie_publiee_est_reduite_et_montre_ses_trous(built):
    file = load(built, TelemetryFile, "Q/telemetry.json")
    fastest, second = file.traces
    assert (fastest.driver_id, second.driver_id) == ("drv_antonelli", "drv_russell")
    assert len(file.position) == len(fastest.speed_kmh) == len(second.delta_ms) == 300
    assert second.delta_ms[-1] == 84_160 - 84_073
    assert fastest.speed_kmh.count(None) == 7
    assert file.is_anchored_on_sectors


# --- Idempotence et reprise ---------------------------------------------------------------------------


def test_relancer_ne_duplique_rien_et_ne_republie_rien(workshop):
    before, files = query(workshop, "SELECT count(*) FROM fact_lap"), workshop.published()
    result = workshop.run()
    assert not result.is_new
    assert workshop.providers.calls == []
    assert query(workshop, "SELECT count(*) FROM fact_lap") == before
    assert workshop.published() == files


def test_reconstruire_depuis_bronze_donne_les_memes_fichiers(workshop, built):
    """Reproductibilité : mêmes réponses brutes, mêmes octets publiés."""
    import shutil

    shutil.rmtree(workshop.settings.silver_dir)
    shutil.rmtree(workshop.settings.publication_dir)
    workshop.settings.gold_path.unlink()
    manifest = workshop.run(offline=True).manifest
    expected = built.engine().releases.current()
    assert [(item.path, item.sha256) for item in manifest.files] == [
        (item.path, item.sha256) for item in expected.files
    ]


def test_une_correction_officielle_ne_change_que_les_fichiers_concernes(workshop):
    def disqualify(payload):
        result = payload["MRData"]["RaceTable"]["Races"][0]["Results"][-1]
        result["status"] = "Disqualified"
        return payload

    before = {item.path: item.sha256 for item in workshop.engine().releases.current().files}
    workshop.providers.alter["jolpica-results"] = disqualify
    workshop.now += timedelta(days=1)
    result = workshop.run(force=True)
    after = {item.path: item.sha256 for item in result.manifest.files}
    changed = {path.removeprefix(f"seasons/2026/{EVENT}/") for path in after if after[path] != before[path]}
    assert result.is_new
    # Les tours et les relais n'ont pas bougé ; seule leur provenance, datée par séance, change. Les fichiers de saison
    # et le circuit qui se servent de ce Grand Prix le datent aussi.
    names = ("results", "laps", "sectors", "strategy", "pace", "stints")
    season = {f"seasons/2026/{name}.json" for name in ("performance", "teammates", "strategies")}
    using = season | {"history/trends.json", "circuits/cir_yas_marina.json"}
    assert changed == {"event.json", *(f"R/{name}.json" for name in names)} | using


def test_les_qualifications_seules_sont_publiables_puis_completees(tmp_path, built):
    from conftest import FakeProviders, Workshop, _settings

    workshop = Workshop(_settings(tmp_path), FakeProviders())
    [partition] = workshop.run("Q").manifest.partitions
    assert (partition.sessions, partition.status) == (["Q"], "provisional")
    [partition] = workshop.run("QR").manifest.partitions
    assert (partition.sessions, partition.status) == (["Q", "R"], "final")


# --- Publication atomique : un échec ne touche jamais la dernière publication valide --------------------


def corrupt_sector(laps):
    for lap in laps:
        if lap["duration_sector_2"]:
            lap["duration_sector_2"] += 1
    return laps


def test_une_validation_echouee_laisse_la_publication_intacte(workshop):
    before = workshop.published()
    workshop.providers.alter["openf1-laps-R"] = corrupt_sector
    with pytest.raises(QualityBlocked, match="sector_sum"):
        workshop.run(force=True)
    assert workshop.published() == before


def test_un_tour_incoherent_isole_est_signale_sans_fausser_les_secteurs(workshop):
    """Austin 2026 : un tour de Lindblad dure 465 s, ses secteurs 113 s. Un seul tour ne doit pas priver du reste."""

    def shorten(laps):
        lap = next(lap for lap in laps if lap["driver_number"] == 12 and lap["duration_sector_1"])
        lap["duration_sector_1"] = 16.0
        return laps

    before = load(workshop, SectorsFile, "Q/sectors.json").results
    workshop.providers.alter["openf1-laps-Q"] = shorten
    assert workshop.run(force=True).is_new
    assert any("trois secteurs" in alert for alert in load(workshop, EventFile, "event.json").quality.warnings)
    assert load(workshop, SectorsFile, "Q/sectors.json").results == before
    assert any(16000 in driver.sector1_ms for driver in load(workshop, LapsFile, "Q/laps.json").drivers)


def test_seuls_les_vrais_arrets_comptent_dans_la_strategie(workshop):
    """Mexico 2026 : des passages datés d'une heure avant le départ, puis 36 minutes d'attente sous drapeau rouge."""

    def suspend(messages):
        blank = messages[0] | dict.fromkeys(("flag", "scope", "sector", "lap_number"))
        return [
            *messages,
            blank | {"date": "2026-12-06T13:45:00+00:00", "category": "Other", "message": "RED FLAG - RACE SUSPENDED"},
            blank | {"date": "2026-12-06T13:47:00+00:00", "category": "SessionStatus", "message": "SESSION STARTED"},
        ]

    def add_stops(stops):
        waiting = {"driver_number": 63, "lap_number": 25, "date": "2026-12-06T13:47:10+00:00", "lane_duration": 125.0}
        phantom = {"driver_number": 12, "lap_number": 1, "date": "2026-12-06T12:08:59+00:00", "lane_duration": None}
        return stops + [stops[0] | {"stop_duration": None} | extra for extra in (waiting, phantom)]

    sql = "SELECT driver_id, stops, pit_lane_total_ms FROM mart_strategy ORDER BY driver_id"
    before = query(workshop, sql)
    workshop.providers.alter |= {"openf1-race_control-R": suspend, "openf1-pit-R": add_stops}
    workshop.run(force=True)
    assert query(workshop, sql) == before
    rejected = workshop.engine().pipeline.lake.read("rejected_record", season=2026, event=EVENT)
    assert rejected.filter(pl.col("table_name") == "pit_stop")["reason"].to_list() == ["before_start"]
    stops = {row.driver_id: row.pit_stops for row in load(workshop, RaceFile, "R/results.json").results}
    assert [(stop.lap, stop.track_status) for stop in stops["drv_russell"] if stop.track_status == "red"] == [
        (25, "red")
    ]


def test_un_relais_attribue_a_une_voiture_absente_est_ecarte_sans_bloquer(workshop, built):
    """OpenF1 a listé un relais pour douze numéros sans voiture, aux qualifications du 29/06/2025."""
    phantom = {"driver_number": 8, "stint_number": 1, "lap_start": 1, "lap_end": 1}
    workshop.providers.alter["openf1-stints-Q"] = lambda stints: [*stints, stints[0] | phantom]
    workshop.run(force=True)
    lake, reference = workshop.engine().pipeline.lake, built.engine().pipeline.lake
    rejected = lake.read("rejected_record", season=2026, event=EVENT).filter(pl.col("reason") == "unknown_car")
    assert rejected.select("table_name", "record_key").rows() == [("stint", f"{EVENT}_Q|8|1")]
    assert lake.read("stint", season=2026, event=EVENT).equals(reference.read("stint", season=2026, event=EVENT))


def test_le_meilleur_tour_ignore_le_depart_et_les_passages_par_les_stands(workshop):
    """Aucun meilleur tour officiel n'en vient : à Silverstone, rentrer aux stands raccourcit le tour de plusieurs
    secondes (Antonelli, tour 9, 06/07/2025)."""
    sql = "SELECT driver_id, best_ms FROM mart_race_pace ORDER BY driver_id"
    before = query(workshop, sql)
    engine = workshop.engine()
    lap = engine.pipeline.lake.read("lap", season=2026, event=EVENT)
    special = pl.col("session_id").str.ends_with("_R") & (
        (pl.col("lap_number") == 1) | pl.col("is_in_lap") | pl.col("is_out_lap")
    )
    faster = pl.when(special).then(70_000).otherwise(pl.col("lap_time_ms")).cast(lap.schema["lap_time_ms"])
    engine.pipeline.lake.write("lap", lap.with_columns(faster.alias("lap_time_ms")), season=2026, event=EVENT)
    engine.build()
    assert query(workshop, sql) == before


def test_une_collecte_interrompue_laisse_la_publication_intacte_puis_reprend(workshop):
    before = workshop.published()
    workshop.providers.fail["openf1-stints-R"] = httpx.Response(503)
    with pytest.raises(SourceUnavailable):
        workshop.run(force=True)
    assert workshop.published() == before
    workshop.providers.fail.clear()
    workshop.providers.calls.clear()
    assert not workshop.run().is_new
    assert workshop.providers.calls == []  # tout le reste venait déjà de Bronze


def test_un_acces_reserve_reporte_la_collecte_sans_echec(workshop):
    before = workshop.published()
    engine = workshop.engine()
    data = engine.pipeline.load_season(2026)
    workshop.providers.fail["openf1-drivers-Q"] = httpx.Response(401, text="Live session")
    done = engine.refresh(data, [Due(EVENT, RACE_DATE, CORRECTED)])
    assert (len(done.deferred), done.failures, engine.journal.outcomes["deferred"]) == (1, [], 1)
    assert [result.is_new for result in done.results] == [False]  # catalogue recalculé, identique
    assert workshop.published() == before


def test_un_grand_prix_en_echec_n_empeche_pas_les_autres(tmp_path, built):
    from datetime import date

    from conftest import FakeProviders, Workshop, _settings

    workshop = Workshop(_settings(tmp_path), FakeProviders())
    engine = workshop.engine()
    data = engine.pipeline.load_season(2026)
    due = [Due("evt_20261004", date(2026, 10, 4), "missing"), Due(EVENT, RACE_DATE, "missing")]
    done = engine.refresh(data, due)
    assert [item.event_id for item in done.results[0].manifest.partitions] == [EVENT]
    assert len(done.failures) == 1
    # Deux mois après la course, un manque n'est plus un retard.
    assert done.failures[0].startswith("evt_20261004 : SessionMissing")
    assert done.deferred == []


@pytest.mark.parametrize("name", ["openf1-location-Q-12", "openf1-car_data-Q-12"])
def test_une_telemetrie_vide_ne_bloque_pas_le_reste(workshop, name):
    workshop.providers.alter[name] = lambda _: []
    manifest = workshop.run(force=True).manifest
    assert not any(entry.kind == "telemetry" for entry in manifest.files)
    assert any("télémétrie" in text for text in load(workshop, EventFile, "event.json").quality.warnings)


def disqualify_last(workshop, **changes):
    """Disqualifie le dernier d'Abu Dhabi, dans les résultats du Grand Prix et dans ceux de la saison."""

    def alter(payload):
        # Une page de résultats peut couper une course en deux : la fin du classement est dans le dernier morceau.
        *_, race = (race for race in payload["MRData"]["RaceTable"]["Races"] if race["date"] == RACE_DATE.isoformat())
        race["Results"][-1] |= {"status": "Disqualified", **changes}
        return payload

    workshop.providers.alter |= {"jolpica-results": alter, "jolpica-season_results": alter}


def test_sans_arret_chez_openf1_ceux_de_jolpica_prennent_le_relais(workshop):
    """OpenF1 ne donne aucun arrêt avant juin 2023. Lire « 0 arrêt » fausserait toutes les stratégies."""
    timing = "SELECT driver_id, lap_number, pit_lane_ms, recorded_at FROM silver.pit_stop ORDER BY ALL"
    strategies = "SELECT driver_id, stops, pit_lane_total_ms FROM mart_strategy ORDER BY ALL"
    laps = "SELECT driver_id, lap_number, is_in_lap, pace_exclusion FROM fact_lap ORDER BY ALL"
    expected, before = query(workshop, timing), (query(workshop, strategies), query(workshop, laps))
    assert workshop.engine().check(EVENT).status_of("pit_stop_source") == "pass"
    workshop.providers.alter["openf1-pit-R"] = lambda _: []
    workshop.run(force=True)
    found = query(workshop, timing)
    assert [row[:3] for row in found] == [row[:3] for row in expected] and len(found) == 7
    # Jolpica arrondit l'heure d'entrée à la seconde inférieure.
    assert all(abs((a[3] - b[3]).total_seconds()) < 2 for a, b in zip(found, expected, strict=True))
    assert (query(workshop, strategies), query(workshop, laps)) == before
    assert query(workshop, "SELECT DISTINCT source, stationary_ms FROM silver.pit_stop") == [("jolpica", None)]
    report = workshop.engine().check(EVENT)
    assert report.status_of("pit_stop_source") == "warn" and not report.blocking


def test_un_disqualifie_garde_ce_statut_meme_si_la_source_lui_laisse_un_rang(workshop):
    """Belgique 2024 : Jolpica classe Russell 20e, avec le statut « Disqualified »."""

    disqualify_last(workshop)
    engine = workshop.engine()
    engine.ingest(RACE_DATE, ["R"], force=["R"])
    engine.build()
    last = "SELECT driver_id, position_text FROM fact_race_result ORDER BY position DESC LIMIT 1"
    ((driver, text),) = query(workshop, last)
    assert text == "D"
    outcome = f"SELECT outcome FROM mart_driver_event WHERE event_id = '{EVENT}' AND driver_id = '{driver}'"
    assert query(workshop, outcome) == [("disqualified",)]


def test_un_disqualifie_annonce_a_zero_tour_ne_passe_pas_pour_un_abandon_au_depart(workshop):
    """Chine 2025 : Jolpica annonce 0 tour pour trois disqualifiés, mais liste leurs 56 tours."""

    disqualify_last(workshop, positionText="D", laps="0", FastestLap={})
    engine = workshop.engine()
    engine.ingest(RACE_DATE, ["R"], force=["R"])
    engine.build()
    assert engine.check(EVENT).status_of("official_laps") == "pass"
    missing = engine.pipeline.lake.read("missing_value", season=2026, event=EVENT)
    reasons = missing.filter((pl.col("table_name") == "race_result") & (pl.col("column_name") == "fastest_lap_ms"))
    assert "disqualifie_sans_detail" in reasons["rule"].to_list()


def test_un_capteur_muet_est_signale_sans_bloquer_la_construction(workshop):
    """Tour 19 de Russell, qualifications de Miami 2025 : 320 mesures, toutes à zéro."""
    channels = ("speed", "rpm", "n_gear", "throttle", "brake")
    workshop.providers.alter["openf1-car_data-Q-63"] = lambda rows: [row | dict.fromkeys(channels, 0) for row in rows]
    workshop.run(force=True)
    assert query(workshop, "SELECT DISTINCT driver_id FROM fact_telemetry_sample") == [("drv_antonelli",)]
    assert workshop.engine().check(EVENT).status_of("telemetry_frozen") == "warn"
    with PerformanceEngine.open(workshop.settings) as engine:
        analysis = engine.compare_laps(RACE_DATE, "Q", "ANT", "RUS")
    assert analysis.results["telemetry"] is None and analysis.results["lap_time_delta_ms"] == 87
    assert any("vitesse toujours nulle" in warning for warning in analysis.warnings)


def test_deux_tours_confondus_par_openf1_sont_retablis_et_signales(workshop, built):
    """Défaut réel du Qatar 2026, reproduit sur les tours 20 et 21 d'Antonelli."""

    def merge(laps):
        first, second = (next(r for r in laps if (r["driver_number"], r["lap_number"]) == (12, n)) for n in (20, 21))
        return [
            second | {"lap_number": 20, "date_start": first["date_start"]} if row is first else row
            for row in laps
            if row is not second
        ]

    workshop.providers.alter["openf1-laps-R"] = merge
    workshop.run(force=True)
    expected, repaired = (
        next(driver for driver in load(source, LapsFile, "R/laps.json").drivers if driver.driver_id == "drv_antonelli")
        for source in (built, workshop)
    )
    assert repaired.lap == expected.lap
    assert repaired.time_ms == expected.time_ms
    assert (repaired.sector1_ms[19], repaired.sector1_ms[20]) == (None, expected.sector1_ms[20])
    warnings = load(workshop, EventFile, "event.json").quality.warnings
    assert any("confondus par OpenF1" in warning and "2 écart(s)" in warning for warning in warnings)


def test_un_pilote_mal_identifie_bloque_tout(workshop):
    """Si OpenF1 attribue le n° 12 à un autre pilote, rien ne doit sortir sous le nom d'Antonelli."""
    from corde.transformations.identity import IdentityConflict

    def swap(drivers):
        next(driver for driver in drivers if driver["driver_number"] == 12)["name_acronym"] = "BEA"
        return drivers

    workshop.providers.alter["openf1-drivers-R"] = swap
    with pytest.raises(IdentityConflict, match="BEA chez OpenF1 et ANT chez Jolpica"):
        workshop.run(force=True)


def test_le_journal_garde_la_trace_de_chaque_requete(workshop):
    workshop.providers.fail["openf1-laps-Q"] = httpx.Response(403)
    with pytest.raises(AccessRestricted):
        workshop.run(force=True)
    [path] = workshop.settings.journal_dir.glob("????-??.jsonl")
    last = json.loads(path.read_text(encoding="utf-8").splitlines()[-1])
    assert (last["event"], last["resource"], last["status"], last["retryable"]) == ("failed", "laps", 403, False)
