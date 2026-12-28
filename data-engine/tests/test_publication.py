"""Contrats, budgets, fusion incrémentale, retour en arrière, planification et fraîcheur."""

from datetime import UTC, date, datetime, timedelta

import polars as pl
import pytest
from conftest import EVENT, NOW, ROOT

from corde.ingestion.refresh import Due, Scheduled, assess_freshness, plan_refresh
from corde.models.publication import EventFile, LapsFile, Partition, SeasonFile
from corde.storage.lake import Lake
from corde.web_exports.contracts import outdated_contracts
from corde.web_exports.release import PublicationRejected

OTHER = "evt_20261129"


def files_of(store, event=EVENT):
    """Fichiers d'un Grand Prix publié, relus sous forme d'objets."""
    from corde.models.publication import FILE_KINDS

    folder = store.current_folder() / "v1"
    return {
        entry.path: FILE_KINDS[entry.kind].model_validate_json((folder / entry.path).read_bytes())
        for entry in store.current().files
        if event in entry.path
    }


def second_event(store):
    """Grand Prix synthétique : copie d'Abu Dhabi sous un autre identifiant."""
    files = {
        path.replace(EVENT, OTHER): content.model_copy(update={"event_id": OTHER})
        for path, content in files_of(store).items()
    }
    [partition] = store.current().partitions
    start = datetime(2026, 11, 29, 16, tzinfo=UTC)
    path = "seasons/2026/season.json"
    season = SeasonFile.model_validate_json((store.current_folder() / "v1" / path).read_bytes())
    events = [
        event.model_copy(update={"sessions": ["Q", "R"]}) if event.event_id == OTHER else event
        for event in season.events
    ]
    files[path] = season.model_copy(update={"events": events})
    return files, partition.model_copy(update={"event_id": OTHER, "race_start_utc": start})


def test_un_nouveau_grand_prix_s_ajoute_sans_toucher_aux_autres(workshop):
    store = workshop.engine().releases
    before = {entry.path: entry.sha256 for entry in store.current().files}
    files, partition = second_event(store)
    manifest = store.publish(files, [partition]).manifest
    after = {entry.path: entry.sha256 for entry in manifest.files}
    assert [item.event_id for item in manifest.partitions] == [OTHER, EVENT]
    assert {path for path in before if before[path] != after[path]} == {"seasons/2026/season.json"}
    assert len(after) == len(before) + len(files) - 1


def test_un_fichier_annonce_mais_absent_est_refuse(workshop):
    store, before = workshop.engine().releases, workshop.published()
    files, partition = second_event(store)
    del files[f"seasons/2026/{OTHER}/R/laps.json"]
    with pytest.raises(PublicationRejected, match=r"absents.*R/laps"):
        store.publish(files, [partition])
    assert workshop.published() == before


@pytest.mark.filterwarnings("ignore:Pydantic serializer")
def test_un_contenu_hors_contrat_est_refuse(workshop):
    store, before = workshop.engine().releases, workshop.published()
    path = f"seasons/2026/{EVENT}/event.json"
    broken = files_of(store)[path].model_copy(update={"season": "deux mille vingt-six"})
    with pytest.raises(PublicationRejected, match="contrat"):
        store.publish({path: broken}, [])
    assert workshop.published() == before


def test_un_fichier_trop_lourd_est_refuse(workshop):
    store, before = workshop.engine().releases, workshop.published()
    store._limits = store._limits | {"max_file_gzip_kb": 1}
    with pytest.raises(PublicationRejected, match="limite fixée à 1 ko"):
        store.publish({}, [])
    assert workshop.published() == before


def test_un_retour_en_arriere_remet_l_ancienne_publication(workshop):
    store = workshop.engine().releases
    first = store.current().publication_id
    files, partition = second_event(store)
    store._now = lambda: NOW + timedelta(days=400)
    second = store.publish(files, [partition]).manifest.publication_id
    assert store.current().publication_id == second
    store.rollback(first)
    assert store.current().publication_id == first


def test_un_retour_vers_une_publication_alteree_est_refuse(workshop):
    store = workshop.engine().releases
    current = store.current().publication_id
    path = store.current_folder() / "v1" / "seasons" / "2026" / EVENT / "R" / "laps.json"
    laps = LapsFile.model_validate_json(path.read_bytes())
    path.write_text(laps.model_copy(update={"notes": ["modifié à la main"]}).model_dump_json(), encoding="utf-8")
    with pytest.raises(PublicationRejected, match="ne correspond plus"):
        store.rollback(current)


def test_les_anciennes_publications_sont_purgees_sauf_les_dernieres(workshop):
    store = workshop.engine().releases
    event = f"seasons/2026/{EVENT}/event.json"
    content = files_of(store)[event]
    for number in range(8):
        store._now = lambda number=number: NOW + timedelta(days=400 + number)
        store.publish({event: content.model_copy(update={"notes": [str(number)]})} | files_of(store) | {
            event: content.model_copy(update={"notes": [str(number)]})}, [])  # fmt: skip
    kept = sorted(path.name for path in (workshop.settings.publication_dir / "releases").iterdir())
    assert len(kept) == 5
    assert store.current().publication_id == kept[-1]


def test_chaque_fichier_publie_porte_sa_licence_et_sa_date(built):
    store = built.engine().releases
    for content in files_of(store).values():
        assert content.provenance.licence == "CC BY-NC-SA 4.0"
        assert content.provenance.sources
        assert content.data_updated_at.tzinfo is not None
    assert "non officiel" in store.current().disclaimer


def test_les_contrats_json_schema_sont_a_jour():
    assert outdated_contracts(ROOT / "contracts" / "v1") == []


def test_le_calendrier_signale_les_grands_prix_sans_donnees(built):
    folder = built.engine().releases.current_folder()
    season = SeasonFile.model_validate_json((folder / "v1/seasons/2026/season.json").read_bytes())
    sessions = {event.name: event.sessions for event in season.events}
    assert len(sessions) == 23
    assert sessions["Bahrain Grand Prix in Malaysia"] == []
    assert [name for name, codes in sessions.items() if codes] == ["Abu Dhabi Grand Prix"]


def test_les_alertes_de_qualite_accompagnent_les_donnees(built):
    event = files_of(built.engine().releases)[f"seasons/2026/{EVENT}/event.json"]
    assert isinstance(event, EventFile)
    assert any("sans mesure voiture" in warning for warning in event.quality.warnings)


# --- Planification -----------------------------------------------------------------------------------

SETTINGS = {
    "refresh": {"settle_h": 4, "window_days": 14},
    "cache": {"provisional_ttl_h": 12},
}
RACE = datetime(2026, 12, 6, 13, tzinfo=UTC)
CALENDAR = [
    Scheduled.planned("evt_20261129", RACE - timedelta(days=7), RACE - timedelta(days=8)),
    Scheduled.planned("evt_20261206", RACE, RACE + timedelta(hours=1) - timedelta(days=1)),
]


def partition(event, start, status, checked):
    return Partition(
        event_id=event, season=2026, race_start_utc=start, sessions=["Q", "R"], status=status,
        data_updated_at=checked, checked_at=checked,
    )  # fmt: skip


def test_les_qualifications_sont_dues_avant_la_course_et_la_course_apres_son_arrivee():
    event = CALENDAR[1:]
    qualifying_end = RACE - timedelta(hours=22)
    assert plan_refresh(event, [], qualifying_end + timedelta(hours=3), SETTINGS) == []
    [due] = plan_refresh(event, [], qualifying_end + timedelta(hours=4), SETTINGS)
    assert (due.reason, due.sessions) == ("missing", ["Q"])
    # Course finie depuis moins de quatre heures : les qualifications déjà en ligne suffisent.
    known = [partition("evt_20261206", RACE, "final", RACE).model_copy(update={"sessions": ["Q"]})]
    assert plan_refresh(event, known, RACE + timedelta(hours=5), SETTINGS) == []
    [due] = plan_refresh(event, known, RACE + timedelta(hours=6), SETTINGS)
    assert (due.reason, due.sessions) == ("new_session", ["Q", "R"])


def test_un_resultat_corrige_rouvre_un_grand_prix_definitif():
    known = [partition(item.event_id, item.start, "final", item.start) for item in CALENDAR]
    later = RACE + timedelta(days=90)
    assert plan_refresh(CALENDAR, known, later, SETTINGS) == []
    [due] = plan_refresh(CALENDAR, known, later, SETTINGS, corrected=frozenset({"evt_20261129"}))
    assert (due.event_id, due.reason) == ("evt_20261129", "corrected")


def test_les_courses_recentes_manquantes_sont_dues_de_la_plus_recente_a_la_plus_ancienne():
    assert plan_refresh(CALENDAR, [], RACE + timedelta(hours=7), SETTINGS) == [
        Due("evt_20261206", date(2026, 12, 6), "missing"),
        Due("evt_20261129", date(2026, 11, 29), "missing"),
    ]


def test_les_courses_anciennes_attendent_une_demande_explicite():
    later = RACE + timedelta(days=60)
    assert plan_refresh(CALENDAR, [], later, SETTINGS) == []
    assert len(plan_refresh(CALENDAR, [], later, SETTINGS, backfill=True)) == 2


def test_un_resultat_provisoire_est_recontrole_et_un_definitif_jamais():
    now = RACE + timedelta(days=2)
    known = [
        partition("evt_20261129", CALENDAR[0].start, "final", now - timedelta(days=1)),
        partition("evt_20261206", RACE, "provisional", now - timedelta(hours=13)),
    ]
    assert [item.event_id for item in plan_refresh(CALENDAR, known, now, SETTINGS)] == ["evt_20261206"]
    known[1] = partition("evt_20261206", RACE, "provisional", now - timedelta(hours=1))
    assert plan_refresh(CALENDAR, known, now, SETTINGS) == []


def test_la_fraicheur_porte_sur_la_derniere_course(built):
    engine = built.engine()
    assert engine.freshness().is_fresh
    calendar = [("evt_20261206", "Abu Dhabi Grand Prix", RACE)]
    lag = timedelta(hours=36)
    without = engine.releases.current().model_copy(update={"partitions": []})
    late = assess_freshness(without, calendar, NOW, lag)
    assert not late.is_fresh
    assert "Abu Dhabi Grand Prix manque depuis 525 h" in late.message
    assert not assess_freshness(None, calendar, NOW, lag).is_fresh
    # Une course trop récente n'est pas encore attendue.
    assert assess_freshness(without, calendar, RACE + timedelta(hours=37), lag).is_fresh


def test_la_premiere_course_d_une_nouvelle_saison_manquante_se_voit(workshop):
    """La saison 2027 n'est pas encore publiée : seul le calendrier collecté permet de voir le retard."""
    lake = Lake(workshop.settings.silver_dir)
    opening = (
        lake.read("event", season=2026)
        .tail(1)
        .with_columns(
            pl.lit("evt_20270307").alias("event_id"),
            pl.lit(2027, pl.Int32).alias("season"),
            pl.lit("Australian Grand Prix").alias("name"),
            pl.lit(datetime(2027, 3, 7, 4, tzinfo=UTC)).cast(pl.Datetime("us", "UTC")).alias("race_start_utc"),
        )
    )
    lake.write("event", opening, season=2027)
    status = workshop.engine().freshness(now=datetime(2027, 3, 9, tzinfo=UTC))
    assert not status.is_fresh
    assert "Australian Grand Prix manque" in status.message
    assert "0 Grand(s) Prix en ligne sur 1 courus en 2027" in status.message
