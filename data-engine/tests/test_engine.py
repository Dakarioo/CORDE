"""Automatisation : historique, corrections, séances en retard, rejeu, entretien, verrou."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import polars as pl
import pytest
from conftest import EVENT, NOW, RACE_DATE, FakeProviders, Workshop, _settings

from corde.engine import Engine, replay
from corde.models.publication import SeasonsIndex, TelemetryFile
from corde.storage.lake import Lake, SchemaMismatch
from corde.storage.lock import AlreadyRunning, exclusive

RACE_START = datetime(2026, 12, 6, 13, tzinfo=UTC)


@pytest.fixture
def fresh(tmp_path):
    """Un moteur sans aucune donnée ni publication."""
    return Workshop(_settings(tmp_path), FakeProviders())


def hashes(manifest):
    return {item.path: item.sha256 for item in manifest.files}


def refresh(workshop, season=2026, **options):
    engine = workshop.engine()
    data, due = engine.plan(season, **options)
    return engine, due, engine.refresh(data, due)


def bottas(payload, **changes):
    """Modifie le résultat de Bottas à Abu Dhabi, chez Jolpica."""
    for race in payload["MRData"]["RaceTable"]["Races"]:
        for result in race["Results"] if race["date"] == "2026-12-06" else ():
            if result["Driver"]["driverId"] == "bottas":
                result |= changes
    return payload


# --- Historique et incrémental ----------------------------------------------------------------------------


def test_la_premiere_actualisation_charge_l_historique_et_publie_le_catalogue(fresh):
    _, due, done = refresh(fresh)
    assert due == []  # la course est hors de la fenêtre de 14 jours : elle attend `--backfill`
    [result] = done.results
    assert result.manifest.seasons == [2025, 2026]
    assert result.manifest.partitions == []


def test_une_seconde_actualisation_n_envoie_rien_et_ne_modifie_rien(workshop):
    refresh(workshop)
    workshop.providers.calls.clear()
    before = workshop.published()
    engine, _, done = refresh(workshop)
    assert workshop.providers.calls == []
    assert [result.is_new for result in done.results] == [False]
    assert workshop.published() == before
    assert {load.status for load in engine.journal.loads} == {"cached", "unchanged"}
    assert sum(load.records_written + load.records_updated + load.records_deleted for load in engine.journal.loads) == 0


def test_seules_les_seances_courues_sont_collectees_puis_completees(fresh):
    fresh.now = RACE_START - timedelta(hours=8)  # samedi soir, qualifications finies depuis longtemps
    _, [due], done = refresh(fresh)
    assert (due.sessions, due.reason) == (["Q"], "missing")
    assert [item.sessions for item in done.results[0].manifest.partitions] == [["Q"]]
    fresh.now = RACE_START + timedelta(hours=7)
    _, [due], done = refresh(fresh)
    assert (due.sessions, due.reason) == (["Q", "R"], "new_session")
    [partition] = done.results[0].manifest.partitions
    assert (partition.sessions, partition.status) == (["Q", "R"], "provisional")


def test_une_seance_pas_encore_en_ligne_est_reportee_puis_reprise_une_heure_plus_tard(fresh):
    fresh.now = RACE_START + timedelta(hours=7)
    fresh.providers.alter["openf1-laps-R"] = lambda _: []
    _, _, done = refresh(fresh)
    assert (len(done.deferred), done.failures) == (1, [])
    assert "laps" in done.deferred[0]
    assert done.results[0].manifest.partitions == []  # le catalogue, lui, est à jour
    fresh.providers.alter.clear()
    fresh.now += timedelta(minutes=61)
    _, _, done = refresh(fresh)
    assert [item.event_id for item in done.results[0].manifest.partitions] == [EVENT]


def test_la_saison_est_relue_tant_que_la_derniere_course_y_manque(fresh):
    fresh.now = RACE_START + timedelta(hours=1)
    for name in ("season_results", "season_qualifying"):
        fresh.providers.alter[f"jolpica-{name}"] = lambda payload: _without_last_race(payload)
    refresh(fresh)
    fresh.providers.alter.clear()
    fresh.providers.calls.clear()
    fresh.now = RACE_START + timedelta(hours=7)  # la réponse a six heures : trop jeune pour expirer d'ordinaire
    _, _, done = refresh(fresh)
    assert fresh.providers.calls.count("jolpica-season_results") == 1
    assert done.failures == []


def _without_last_race(payload):
    table = payload["MRData"]["RaceTable"]
    kept = [race for race in table["Races"] if race["date"] != "2026-12-06"]  # une course peut occuper deux pages
    payload["MRData"]["total"] = str(sum(len(race.get("Results") or race["QualifyingResults"]) for race in kept))
    table["Races"] = kept
    return payload


def test_une_nouvelle_saison_sans_calendrier_ne_perd_rien(workshop):
    refresh(workshop)
    workshop.now = datetime(2027, 1, 3, tzinfo=UTC)
    before = hashes(workshop.engine().releases.current())
    _, due, done = refresh(workshop, season=2027)
    assert (due, done.failures) == ([], [])
    assert hashes(done.results[0].manifest) == before


# --- Corrections -------------------------------------------------------------------------------------------


def test_une_correction_tardive_est_reperee_historisee_et_publiee(workshop):
    refresh(workshop)
    before = hashes(workshop.engine().releases.current())
    for name in ("jolpica-season_results", "jolpica-results"):
        workshop.providers.alter[name] = lambda payload: bottas(payload, status="Accident")
    workshop.now += timedelta(days=2)  # résultat définitif depuis deux semaines
    workshop.providers.calls.clear()
    engine, [due], done = refresh(workshop)
    assert (due.event_id, due.reason) == (EVENT, "corrected")
    after = hashes(done.results[0].manifest)
    assert after[f"seasons/2026/{EVENT}/R/results.json"] != before[f"seasons/2026/{EVENT}/R/results.json"]
    # Bronze garde les deux versions, le journal garde l'ancienne valeur.
    assert len(list(workshop.settings.bronze_dir.glob("jolpica/results/*/*.meta.json"))) == 2
    [path] = workshop.settings.journal_dir.glob("changes-*.jsonl")
    changes = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    [cell] = next(item for item in changes if item["table"] == "race_result")["cells"]
    assert (cell["column"], cell["before"], cell["after"]) == ("status", "Retired", "Accident")
    [load] = [item for item in engine.journal.loads if item.entity == "race_result"]
    assert (load.status, load.records_updated, load.records_written) == ("loaded", 1, 0)
    # Une fois publiée, la correction ne redemande plus rien.
    assert refresh(workshop)[1] == []


def test_des_points_qui_ne_font_plus_le_classement_bloquent_la_publication(workshop):
    def inflate(payload):
        for race in payload["MRData"]["RaceTable"]["Races"][:3]:
            for result in race["Results"]:
                result["points"] = "26"
        return payload

    before = workshop.published()
    workshop.providers.alter["jolpica-season_results"] = inflate
    workshop.now += timedelta(days=1)
    _, _, done = refresh(workshop)
    assert done.results == []
    assert "season_points" in done.failures[0]
    assert workshop.published() == before


# --- Recalcul, rejeu, entretien ---------------------------------------------------------------------------


@pytest.mark.parametrize("from_bronze", [False, True])
def test_recalculer_les_exports_redonne_les_memes_octets_sans_requete(workshop, from_bronze):
    workshop.now += timedelta(days=60)
    result = workshop.engine(offline=True).export(from_bronze=from_bronze)
    assert not result.is_new
    assert workshop.providers.calls == []


def test_reconstruire_couvre_aussi_les_grands_prix_jamais_publies(fresh):
    """Silverstone 2026, collecté sans être publié, bloquait tout après l'ajout d'une colonne au modèle."""
    engine = fresh.engine()
    engine.ingest(RACE_DATE, ["Q", "R"], ["ANT", "RUS"])
    [path] = engine.pipeline.lake.files("pit_stop")
    pl.read_parquet(path).drop("track_status").write_parquet(path)
    with pytest.raises(SchemaMismatch):
        fresh.engine(offline=True).export()
    assert fresh.engine(offline=True).export(from_bronze=True).is_new


def test_la_comparaison_publiee_garde_ses_pilotes(workshop):
    workshop.engine(offline=True).export(from_bronze=True)
    folder = workshop.engine().releases.current_folder()
    path = folder / "v1" / "seasons" / "2026" / EVENT / "Q" / "telemetry.json"
    traces = TelemetryFile.model_validate_json(path.read_bytes()).traces
    assert [trace.driver_id for trace in traces] == ["drv_antonelli", "drv_russell"]


def test_un_calcul_passe_se_refait_a_l_identique_apres_une_correction(workshop, tmp_path):
    before = hashes(workshop.engine().releases.current())
    workshop.providers.alter["jolpica-results"] = lambda payload: bottas(payload, status="Accident")
    workshop.now += timedelta(days=2)
    corrected = workshop.run(force=True).manifest
    assert hashes(corrected) != before
    untouched = workshop.published()
    past = replay(workshop.settings, RACE_DATE, ["Q", "R"], NOW + timedelta(hours=1), tmp_path / "rejeu").manifest
    assert past.partitions[0].event_id == EVENT
    # Le rejeu choisit la première ligne comme comparaison : seul ce choix, pris à la main ici, peut différer.
    differing = {path for path, digest in hashes(past).items() if before.get(path) != digest}
    assert differing <= {f"seasons/2026/{EVENT}/Q/telemetry.json", f"seasons/2026/{EVENT}/event.json"}
    assert workshop.published() == untouched


def test_l_entretien_relit_les_saisons_et_signale_un_fichier_abime(workshop):
    body = next(workshop.settings.bronze_dir.glob("openf1/weather/*/*.json.gz"))
    body.write_bytes(b"abime")
    done, reports = workshop.engine().maintain()
    assert [text for text in done.failures if "Bronze altéré" in text and "openf1/weather" in text]
    assert workshop.providers.calls.count("jolpica-season_results-2025") == 1
    assert [report.subject for report in reports] == [EVENT]


def test_l_entretien_continue_quand_une_saison_change_de_structure(workshop):
    def rename(payload):
        for race in payload["MRData"]["RaceTable"]["Races"]:
            for result in race["Results"]:
                result["pts"] = result.pop("points")
        return payload

    before = workshop.published()
    workshop.providers.alter["jolpica-season_results-2025"] = rename
    done, _ = workshop.engine().maintain()
    assert len(done.failures) == 1
    assert "season_2025" in done.failures[0]
    assert "SchemaChanged" in done.failures[0]
    assert workshop.providers.calls.count("jolpica-season_results") == 1
    assert workshop.published() == before


# --- Plan sans requête et verrou --------------------------------------------------------------------------


def test_le_plan_tire_de_la_publication_n_envoie_aucune_requete(fresh):
    fresh.now = RACE_START - timedelta(hours=8)
    refresh(fresh)
    fresh.providers.calls.clear()
    assert fresh.engine().plan_from_publication() == []
    fresh.now = RACE_START + timedelta(hours=7)
    [due] = fresh.engine().plan_from_publication()
    assert (due.event_id, due.reason) == (EVENT, "new_session")
    assert fresh.providers.calls == []


def test_le_quota_tient_compte_des_commandes_precedentes(fresh):
    """Constaté le 28/12/2026 : deux commandes de suite ont dépassé la limite d'OpenF1, chacune repartant de zéro."""
    for name, limit in (("jolpica", (1000, 1.0)), ("openf1", (1, 60.0))):
        source = fresh.settings.sources[name]
        fresh.settings.sources[name] = source.model_copy(update={"rate_limits": (limit,)})
    pauses = []
    for expected in (0, 1):
        engine = Engine(
            fresh.settings, transport=httpx.MockTransport(fresh.providers), sleep=pauses.append, now=lambda: NOW
        )
        engine.pipeline.load_season(2026, force=True)  # une seule requête à OpenF1 : le calendrier
        assert len(pauses) == expected
    assert 50 < pauses[0] <= 60


def test_deux_ecritures_simultanees_sont_impossibles(tmp_path):
    with exclusive(tmp_path), pytest.raises(AlreadyRunning), exclusive(tmp_path):
        pass
    with exclusive(tmp_path):  # libéré à la sortie
        pass


# --- Anomalies conservées ---------------------------------------------------------------------------------


def test_les_doublons_recus_sont_ecartes_et_conserves(workshop):
    workshop.providers.alter["openf1-car_data-Q-12"] = lambda rows: rows + rows[100:103]
    workshop.run(force=True)
    lake = Lake(workshop.settings.silver_dir)
    rejected = lake.read("rejected_record", season=2026, event=EVENT).filter(pl.col("table_name") == "telemetry_car")
    assert rejected["reason"].to_list() == ["identical_duplicate"] * 3
    assert json.loads(rejected["raw_value"][0])["driver_id"] == "drv_antonelli"
    report = workshop.engine().check(EVENT)
    assert report.status_of("rejected_records") == "info"
    assert report.blocking == []


def test_l_index_dit_ce_qui_est_charge_et_ce_qui_est_detaille(built):
    folder = built.engine().releases.current_folder()
    index = SeasonsIndex.model_validate_json((folder / "v1" / "seasons" / "index.json").read_bytes())
    rows = {row.season: (row.events, row.finished, row.detailed, row.is_complete) for row in index.seasons}
    assert rows == {2025: (24, 24, 0, True), 2026: (23, 23, 1, True)}
    assert {row.season: row.leading_driver_id for row in index.seasons} == {
        2025: "drv_norris", 2026: "drv_antonelli",
    }  # fmt: skip


def test_un_fournisseur_en_panne_laisse_la_publication_en_place(workshop):
    before = workshop.published()
    for name in ("season_results", "races"):
        workshop.providers.fail[f"jolpica-{name}"] = httpx.Response(503)
    workshop.now += timedelta(days=1)
    with pytest.raises(Exception, match="503"):
        workshop.engine().plan(2026)
    assert workshop.published() == before
