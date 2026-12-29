"""Chaîne historique F1DB : connecteur, versions, contrat, identités, indépendance, exports et droits.

L'archive de test est un extrait réel de F1DB (saisons 2025 et 2026, licence CC BY 4.0). GitHub est simulé : toute
requête vers un autre serveur fait échouer le test.
"""

import hashlib
import importlib.util
import json
import re
from datetime import UTC, date, datetime, timedelta

import httpx
import polars as pl
import pytest
from conftest import FIXTURES, ROOT, _settings

from corde.analytics.gold import connect
from corde.config import Authorization, Settings
from corde.connectors.f1db import ReleaseRejected
from corde.connectors.http import NotFound, SourceUnavailable
from corde.ingestion.f1db import F1dbEngine, NotCollected
from corde.models.f1db import ARCHIVE, FILES, read_archive, read_table
from corde.models.publication import SeasonResultsFile
from corde.models.raw import SchemaChanged
from corde.quality.reconcile import compare_values, match_identities
from corde.transformations.f1db import OUTCOMES, F1dbIdentity, build_season, race_start
from corde.transformations.identity import PREFIX, IdentityConflict
from corde.web_exports.public import PublicStore, history_due, prepare_public
from corde.web_exports.reader import GoldReader
from corde.web_exports.release import PublicationRejected

BODY = (FIXTURES / "f1db" / ARCHIVE).read_bytes()
VERSION, TABLES = read_archive(BODY)
LICENCE = "4ea99c213c5c0c005ae4e80df8e52169d06896ec"
NOW = datetime(2026, 12, 29, 9, tzinfo=UTC)


def _script():
    spec = importlib.util.spec_from_file_location("make_f1db_fixture", ROOT / "scripts" / "make_f1db_fixture.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


pack = _script().pack


class FakeGitHub:
    """Versions publiées de F1DB. `assets` : contenu de l'archive, par version, de la plus ancienne à la dernière."""

    def __init__(self, **releases: bytes) -> None:
        self.releases = {tag.replace("_", "."): body for tag, body in releases.items()} or {f"v{VERSION}": BODY}
        self.calls: list[str] = []
        self.licence = LICENCE
        self.prerelease = False
        self.checksum: str | None = None
        self.missing: set[str] = set()
        self.reuploaded = 0
        self.fail: httpx.Response | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.github.com", f"requête inattendue vers {request.url.host}"
        path = request.url.path.removeprefix("/repos/f1db/f1db")
        self.calls.append(path)
        if self.fail:
            return self.fail
        tags = list(self.releases)
        if path == "/releases/latest":
            return self._release(tags[-1])
        if path.startswith("/releases/tags/"):
            tag = path.rsplit("/", 1)[1]
            return self._release(tag) if tag in tags else httpx.Response(404, json={"message": "Not Found"})
        if path == "/contents/LICENSE":
            url = f"https://github.com/f1db/f1db/blob/{request.url.params['ref']}/LICENSE"
            return httpx.Response(200, json={"sha": self.licence, "html_url": url})
        number = int(path.rsplit("/", 1)[1])
        assert request.headers["accept"] == "application/octet-stream"
        body = self.releases[tags[number // 10 % 10]]
        digest = self.checksum or hashlib.sha256(body).hexdigest()
        return httpx.Response(200, content=body if number % 10 == 1 else f"{digest}  {ARCHIVE}\n".encode())

    def _release(self, tag: str) -> httpx.Response:
        base = list(self.releases).index(tag) * 10 + self.reuploaded * 100
        names = {ARCHIVE: base + 1, "checksums_sha256.txt": base + 2}
        return httpx.Response(
            200,
            json={
                "tag_name": tag, "draft": False, "prerelease": self.prerelease, "published_at": "2026-12-06T21:45:59Z",
                "html_url": f"https://github.com/f1db/f1db/releases/tag/{tag}",
                "assets": [
                    {"name": name, "id": number, "state": "uploaded"}
                    for name, number in names.items() if name not in self.missing
                ],
            },
        )  # fmt: skip


@pytest.fixture
def settings(tmp_path):
    found = _settings(tmp_path)
    found.pipeline["f1db"]["first_season"] = 2025
    return found


@pytest.fixture
def github():
    return FakeGitHub()


@pytest.fixture
def engine(settings, github):
    return start(settings, github)


def start(settings, github, now=NOW):
    return F1dbEngine(settings, transport=httpx.MockTransport(github), sleep=lambda _: None, now=lambda: now)


def load(settings, github, now=NOW):
    engine = start(settings, github, now)
    engine.collect()
    engine.build()
    return engine


def authorize(settings, *sources, categories=("results", "statistics"), text_version=LICENCE):
    for name in sources:
        proof = Authorization(
            categories=categories, basis="licence", reference="accord fictif, propre à ce test", verified_by="test",
            obtained_on=date(2026, 12, 29), conditions="attribution demandée", restrictions="aucune, essai local",
            justification="texte fictif, propre à ce test", text_version=text_version,
        )  # fmt: skip
        update = {"public_redistribution": True, "authorization": proof}
        settings.sources[name] = settings.sources[name].model_copy(update=update)


def edited(edit, version=VERSION):
    """Archive dont une table a été modifiée."""
    tables = dict(TABLES)
    edit(tables)
    return pack(version, tables)


def tree(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


# --- Connecteur et versions -------------------------------------------------------------------------------


def test_une_version_nouvelle_est_telechargee_verifiee_et_decrite(engine, github):
    stored = engine.collect()
    assert (stored.tag, stored.version, stored.archive()) == (f"v{VERSION}", VERSION, BODY)
    assert stored.meta["sha256"] == hashlib.sha256(BODY).hexdigest()
    assert stored.meta["licence_text"] == LICENCE
    assert stored.collected_at == NOW
    assert stored.meta["url"].endswith(f"/releases/tag/v{VERSION}")
    assert github.calls == ["/releases/latest", "/releases/assets/2", "/releases/assets/1", "/contents/LICENSE"]


def test_une_version_deja_connue_n_est_pas_retelechargee(settings, github):
    first = start(settings, github).collect()
    github.calls.clear()
    again = start(settings, github, NOW + timedelta(days=1)).collect()
    assert github.calls == ["/releases/latest"]
    assert again.meta == first.meta  # la date de première collecte ne bouge pas : les exports non plus
    assert again.checked_at == NOW + timedelta(days=1)


def test_une_nouvelle_version_garde_l_ancienne_et_permet_d_y_revenir_sans_reseau(settings):
    newer = edited(lambda tables: None, "2027.1.0")
    github = FakeGitHub(**{f"v{VERSION}".replace(".", "_"): BODY})
    old = load(settings, github)
    before = tree(old.settings.silver_dir)
    github.releases["v2027.1.0"] = newer
    assert start(settings, github).collect().version == "2027.1.0"
    assert len(list(old.bronze.root.glob("v*"))) == 2
    github.fail = httpx.Response(500)
    back = start(settings, github)
    assert back.collect(f"v{VERSION}", offline=True).version == VERSION
    back.build()
    changed = {path for path, body in tree(back.settings.silver_dir).items() if before[path] != body}
    assert {path.split("/")[0] for path in changed} <= {"season_provenance"}  # seule la date de contrôle avance


def test_une_archive_redeposee_sous_le_meme_nom_est_une_autre_copie(settings, github):
    start(settings, github).collect()
    github.reuploaded = 1
    github.releases = {f"v{VERSION}": edited(lambda t: t.update({"grands-prix": t["grands-prix"].head(40)}))}
    engine = start(settings, github)
    assert engine.collect().archive() != BODY
    assert len(list(engine.bronze.root.glob("v*"))) == 2


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (lambda g: setattr(g, "checksum", "0" * 64), "empreinte"),
        (lambda g: setattr(g, "missing", {"checksums_sha256.txt"}), "fichiers absents"),
        (lambda g: setattr(g, "prerelease", True), "version stable"),
        (lambda g: g.releases.update({"v2026.24.0": BODY}), "se présente comme"),
    ],
)
def test_une_version_douteuse_n_entre_pas_en_bronze(engine, github, damage, message):
    damage(github)
    with pytest.raises(ReleaseRejected, match=message):
        engine.collect()
    assert engine.bronze.current() is None


def test_une_version_provisoire_ne_se_charge_que_nommement(settings, github):
    github.prerelease = True
    assert start(settings, github).collect(f"v{VERSION}").version == VERSION
    with pytest.raises(NotFound):
        start(settings, github).collect("v1999.1.0")


def test_une_panne_laisse_la_version_en_service(settings, github):
    before = tree(load(settings, github).settings.data_dir / "silver")
    github.fail = httpx.Response(503)
    engine = start(settings, github)
    with pytest.raises(SourceUnavailable):
        engine.collect()
    assert engine.bronze.current().version == VERSION
    assert tree(engine.settings.silver_dir) == before


def test_une_archive_alteree_est_reperee(engine):
    stored = engine.collect()
    (stored.folder / ARCHIVE).write_bytes(BODY + b"x")
    with pytest.raises(ValueError, match="Bronze altéré"):
        engine.build()


def test_sans_archive_la_construction_s_explique(engine):
    with pytest.raises(NotCollected, match="corde f1db"):
        engine.build()
    with pytest.raises(NotCollected):
        engine.collect(offline=True)


# --- Contrat ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (lambda t: t.update({"races": t["races"].drop("date")}), "colonnes absentes"),
        (lambda t: t.update({"races": t["races"].with_columns(pl.lit("hier").alias("date"))}), "races"),
        (lambda t: t.update({"drivers": t["drivers"].with_columns(pl.lit(None).alias("lastName"))}), "vides"),
    ],
)
def test_un_schema_rompu_arrete_tout_avant_bronze(settings, github, edit, message):
    before = tree(load(settings, github).settings.silver_dir)
    github.releases["v2027.1.0"] = edited(edit, "2027.1.0")
    engine = start(settings, github)
    with pytest.raises(SchemaChanged, match=message):
        engine.collect()
    assert engine.bronze.current().version == VERSION
    assert tree(engine.settings.silver_dir) == before


def test_un_fichier_manquant_ou_illisible_est_refuse():
    with pytest.raises(SchemaChanged, match="illisible"):
        read_archive(b"pas une archive")
    with pytest.raises(SchemaChanged, match=r"absent de l'archive"):
        read_archive(_without("package/data/f1db-races.csv"))


def _without(name):
    import gzip
    import io
    import tarfile

    raw = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(BODY)) as source, tarfile.open(fileobj=raw, mode="w") as target:
        for entry in source.getmembers():
            if entry.name != name:
                target.addfile(entry, source.extractfile(entry))
    return gzip.compress(raw.getvalue())


def test_une_colonne_ou_un_fichier_ajoute_est_ignore():
    """Le schéma de 2027 ajoute des fichiers et des colonnes : il doit passer sans changement."""
    races = TABLES["races"].with_columns(pl.lit("x").alias("nouvelle"))
    tables = {**TABLES, "races": races}
    version, found = read_archive(pack("2027.0.0", tables, {"package/data/f1db-inconnu.csv": b"a\n1\n"}))
    assert version == "2027.0.0" and found.keys() == FILES.keys()
    assert found["races"].equals(TABLES["races"])


def test_un_texte_vide_se_lit_comme_une_absence():
    body = b'"year","positionNumber","driverId","points"\n2026,,"a",0\n'
    assert read_table("seasons-driver-standings", body).rows() == [(2026, None, "a", 0.0)]


# --- Transformations --------------------------------------------------------------------------------------


def season(edit=lambda tables: None, year=2026, crosswalk=None):
    tables = dict(TABLES)
    edit(tables)
    return build_season(year, tables, F1dbIdentity(crosswalk or Settings.load(ROOT).f1db_identity))


def test_les_resultats_redonnent_les_classements(engine):
    engine.collect()
    assert engine.build() == [2025, 2026]
    reports = engine.check()
    assert [report.subject for report in reports] == ["season_2025", "season_2026"]
    for report in reports:
        assert report.counts()["pass"] >= 40
        assert not report.blocking and not [item for item in report.results if item.status == "warn"]


def test_les_codes_de_resultat_gardent_leur_sens():
    results = season()["season_result"]
    assert set(results["position_text"].str.replace(r"^\d+$", "rang")) <= {"rang", *OUTCOMES.values()}
    raced = results.filter(pl.col("session_code") == "R")
    pit_lane = TABLES["races-race-results"].join(
        TABLES["races"].filter(pl.col("year") == 2026).select(pl.col("id").alias("raceId")), on="raceId"
    )
    assert (raced["grid"] == 0).sum() == (pit_lane["gridPositionText"] == "PL").sum() > 0
    unknown = TABLES["races-race-results"].with_columns(pl.lit("???").alias("positionText"))
    with pytest.raises(IdentityConflict, match="code de résultat inconnu"):
        season(lambda t: t.update({"races-race-results": unknown}))


def test_une_place_de_grille_inconnue_reste_vide():
    results = pl.concat([season(year=year)["season_result"] for year in (2025, 2026)])
    empty = results.filter(pl.col("grid").is_null())
    assert empty.height > 0
    assert set(empty["position_text"]) == {"W"}


def test_un_nombre_de_tours_inconnu_reste_vide():
    """Las Vegas 2025 : deux voitures disqualifiées après l'arrivée, sans nombre de tours. Un non-partant en a zéro."""
    results = pl.concat([season(year=year)["season_result"] for year in (2025, 2026)])
    unknown = results.filter(pl.col("laps").is_null())
    assert {"drv_norris", "drv_piastri"} <= set(unknown["driver_id"])
    assert set(unknown["position_text"]) == {"D"}
    assert set(results.filter(pl.col("position_text") == "W")["laps"]) == {0}


def test_les_victoires_se_comptent_sur_les_courses_seulement():
    frames = season()
    won = frames["season_result"].filter((pl.col("session_code") == "R") & (pl.col("position_text") == "1"))
    assert frames["driver_standing"]["wins"].sum() == won.height == frames["event"].height
    assert frames["constructor_standing"]["wins"].sum() == won.height


def test_un_sprint_sans_date_est_reconnu_a_ses_resultats():
    undated = TABLES["races"].with_columns(pl.lit(None, pl.Date).alias("sprintRaceDate"))
    assert season(lambda t: t.update({"races": undated}))["event"]["has_sprint"].sum() == 6
    assert season()["event"]["has_sprint"].sum() == 6


def test_une_course_sans_heure_commence_a_minuit_utc():
    assert race_start(date(2023, 11, 19), None) == datetime(2023, 11, 19, tzinfo=UTC)
    assert race_start(date(2023, 11, 19), "06:00") == datetime(2023, 11, 19, 6, tzinfo=UTC)


def test_un_engagement_exclu_puis_remplace_ne_compte_qu_une_fois():
    """Force India en 2018 : deux lignes au classement pour une même écurie."""
    standing = TABLES["seasons-constructor-standings"]
    team = standing.filter(pl.col("year") == 2026).head(1)
    excluded = team.with_columns(
        pl.lit(None, pl.Int64).alias("positionNumber"), pl.lit("EX").alias("positionText"), pl.lit(0.0).alias("points")
    )
    frames = season(lambda t: t.update({"seasons-constructor-standings": pl.concat([standing, excluded])}))
    assert frames["constructor_standing"].equals(season()["constructor_standing"])


# --- Identités --------------------------------------------------------------------------------------------


def test_les_identites_sont_prouvees_face_a_jolpica(built, engine):
    """Mêmes pilotes, écuries et circuits que Jolpica, retrouvés sans jamais comparer un nom."""
    engine.collect()
    engine.build()
    matches = match_identities(built.engine().pipeline.lake, engine.lake, [2025, 2026])
    raced = [match for match in matches if match.candidate_ids]
    assert {match.entity for match in raced} == {"driver", "constructor", "circuit"}
    assert len(raced) > 30
    for match in raced:
        assert match.is_proven, match
        assert match.candidate_ids == (match.reference_id,), match


def test_les_points_et_les_classements_sont_ceux_de_jolpica(built, engine):
    engine.collect()
    engine.build()
    _, fields = compare_values(built.engine().pipeline.lake, engine.lake, [2025, 2026])
    found = {(item.table, item.column): item for item in fields}
    for key in (
        ("season_result", "points"), ("season_result", "constructor_id"), ("driver_standing", "points"),
        ("driver_standing", "wins"), ("event", "circuit_id"), ("driver", "date_of_birth"),
    ):  # fmt: skip
        assert found[key].compared > 0 and found[key].equal == found[key].compared, key


def test_la_table_de_correspondance_ne_contient_que_des_exceptions():
    for entity, pairs in Settings.load(ROOT).f1db_identity.items():
        rule = F1dbIdentity({})
        for key, internal in pairs.items():
            assert re.fullmatch(rf"{PREFIX[entity]}_[a-z_]+", internal), key
            assert rule.internal(entity, key) != internal, f"{key} : la règle suffit"


def test_deux_entites_sur_un_meme_identifiant_arretent_le_chargement():
    clash = {"driver": {"lewis-hamilton": "drv_meme", "george-russell": "drv_meme"}}
    with pytest.raises(IdentityConflict, match="même identifiant"):
        season(crosswalk=clash)


def test_un_rapprochement_ambigu_est_signale_et_non_devine(built, engine):
    engine.collect()
    engine.build()
    people = engine.lake.read("driver", season=2026)
    [antonelli] = people.filter(pl.col("driver_id") == "drv_antonelli").rows(named=True)
    twin = pl.DataFrame([antonelli | {"driver_id": "drv_jumeau"}], schema=people.schema)
    engine.lake.write("driver", pl.concat([people, twin]), season=2026)
    matches = match_identities(built.engine().pipeline.lake, engine.lake, [2026])
    [found] = [match for match in matches if match.reference_id == "drv_antonelli"]
    assert (found.is_proven, found.candidate_ids) == (False, ("drv_antonelli", "drv_jumeau"))


# --- Reconstruction ---------------------------------------------------------------------------------------


def test_reconstruire_ne_change_rien(settings, github):
    engine = load(settings, github)
    before = tree(engine.settings.silver_dir)
    again = start(settings, github)
    again.build()
    assert tree(engine.settings.silver_dir) == before
    assert {load.status for load in again.journal.loads} == {"unchanged"}


def test_une_correction_est_historisee(settings, github):
    load(settings, github)
    standings = TABLES["seasons-driver-standings"]
    fixed = standings.with_columns(
        pl.when(pl.col("positionNumber") == 1).then(400.0).otherwise("points").alias("points")
    )
    github.releases["v2026.23.1"] = edited(lambda t: t.update({"seasons-driver-standings": fixed}), "2026.23.1")
    engine = load(settings, github)
    [path] = engine.settings.journal_dir.glob("changes-*.jsonl")
    changes = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    cells = [cell for change in changes if change["table"] == "driver_standing" for cell in change["cells"]]
    assert {(cell["column"], cell["after"]) for cell in cells} == {("points", 400.0)}
    assert len(cells) == 2


def test_revenir_a_une_version_plus_courte_retire_la_saison_en_trop(settings, github):
    load(settings, github)
    races = TABLES["races"]
    only = edited(lambda t: t.update({"races": races.filter(pl.col("year") == 2025)}), "2026.0.1")
    github.releases["v2026.0.1"] = only
    engine = load(settings, github)
    assert not list(engine.lake.root.glob("*/season=2026"))


# --- Indépendance -----------------------------------------------------------------------------------------


def test_la_chaine_n_a_besoin_d_aucune_autre_source(settings, github):
    """Dossier vierge et réseau limité à GitHub : tout ce qui est exporté vient donc de F1DB."""
    load(settings, github)
    authorize(settings, "f1db")
    result, withheld = prepare_public(settings, lambda: NOW)
    assert withheld == {}
    assert {path.name for path in settings.data_dir.iterdir()} == {"f1db"}
    folder = result.folder / "v1"
    for entry in result.manifest.files:
        content = json.loads((folder / entry.path).read_bytes())
        assert [source["provider"] for source in content["provenance"]["sources"]] == ["f1db"], entry.path
        assert content["provenance"]["licence"] == "CC BY 4.0"
        if entry.kind != "metrics":
            assert not re.search(rb"jolpica|openf1", (folder / entry.path).read_bytes(), re.I), entry.path
    # Le dictionnaire décrit aussi les indicateurs absents d'ici. Il ne doit attribuer à Jolpica aucune valeur de F1DB.
    needed = {item["id"]: item["sources"] for item in json.loads((folder / "metrics.json").read_bytes())["metrics"]}
    assert needed["wins"] == ["f1db"]
    assert needed["race_pace"] == ["openf1", "f1db"]
    assert not any("jolpica" in sources for sources in needed.values())


# --- Exports et provenance --------------------------------------------------------------------------------


@pytest.fixture
def public(settings, github):
    load(settings, github)
    authorize(settings, "f1db")
    result, _ = prepare_public(settings, lambda: NOW)
    return result


def read(result, path):
    return json.loads((result.folder / "v1" / path).read_bytes())


def test_chaque_export_declare_tout_ce_que_la_licence_demande(public):
    for entry in public.manifest.files:
        provenance = read(public, entry.path)["provenance"]
        [source] = provenance["sources"]
        assert source["version"] == VERSION
        assert source["url"] == f"https://github.com/f1db/f1db/releases/tag/v{VERSION}"
        assert source["collected_at"].startswith("2026-12-29T09:00")
        assert provenance["licence_url"] == "https://creativecommons.org/licenses/by/4.0/"
        assert "F1DB (https://github.com/f1db/f1db)" in provenance["attribution"][0]
        assert len(provenance["changes"]) == 3
    [source] = public.manifest.sources
    assert (source.provider, source.version, source.licence) == ("f1db", VERSION, "CC BY 4.0")
    assert "non officiel" in public.manifest.disclaimer
    assert "non commercial" not in public.manifest.disclaimer  # CC BY 4.0 ne le demande pas


def test_les_resultats_de_saison_suffisent_a_une_page_de_grand_prix(public):
    file = SeasonResultsFile.model_validate(read(public, "seasons/2026/results.json"))
    event = "evt_20261206"
    [race] = [item for item in file.sessions if (item.event_id, item.session) == (event, "R")]
    assert race.results[0].finish == "1" and race.results[0].total_time_ms and race.results[0].laps
    [qualifying] = [item for item in file.qualifying if item.event_id == event]
    assert qualifying.results[0].position == 1 and all(qualifying.results[0].phases_ms)
    assert qualifying.results[0].gap_pct == 0
    [stops] = [item for item in file.pit_stops if item.event_id == event]
    assert len(stops.stops) >= 15 and all(item.pit_lane_ms for item in stops.stops)


def test_la_meme_version_ne_cree_pas_de_nouvelle_publication(settings, github, public):
    load(settings, github, NOW + timedelta(days=2))
    again, _ = prepare_public(settings, lambda: NOW + timedelta(days=2))
    assert not again.is_new
    assert again.manifest.publication_id == public.manifest.publication_id


def test_un_fichier_ne_mele_jamais_deux_licences(settings, github):
    engine = load(settings, github)
    with connect(engine.settings.gold_path, read_only=True) as gold:
        reader = GoldReader(gold, engine.settings)
        moment = {"resource": "x", "collected_at": NOW}
        with pytest.raises(ValueError, match="plusieurs licences"):
            reader._origin([{"provider": "f1db", **moment}, {"provider": "openf1", **moment}])


# --- Droits -----------------------------------------------------------------------------------------------


def test_l_accord_de_f1db_n_ouvre_aucune_autre_source(settings):
    authorize(settings, "f1db")
    assert settings.authorized_sources == ["f1db"]
    assert (settings.public_base, settings.can_publish_data) == ("f1db", False)
    assert settings.may_publish("season", {"f1db"})
    assert not settings.may_publish("laps", {"f1db"})
    for other in ("jolpica", "openf1"):
        assert not settings.may_publish("season", {other})
        assert not settings.may_publish("season", {"f1db", other})


@pytest.mark.parametrize(
    ("sources", "base"),
    [
        ((), None), (("openf1",), None), (("jolpica",), "jolpica"), (("f1db", "openf1"), "f1db"),
        (("f1db", "jolpica"), "f1db"), (("f1db", "jolpica", "openf1"), "complete"),
    ],
)  # fmt: skip
def test_la_base_des_exports_depend_des_seuls_accords(settings, sources, base):
    authorize(settings, *sources)
    assert settings.public_base == base


def test_un_texte_de_licence_modifie_arrete_la_mise_en_ligne(settings, github):
    load(settings, github)
    authorize(settings, "f1db", text_version="0" * 40)
    with pytest.raises(PublicationRejected, match="texte de licence"):
        prepare_public(settings)
    assert PublicStore(settings).current() is None


def test_une_categorie_non_couverte_reste_dehors(settings, github):
    load(settings, github)
    authorize(settings, "f1db", categories=("results",))
    result, withheld = prepare_public(settings)
    kinds = {entry.kind for entry in result.manifest.files}
    assert {"season", "season_results", "metrics"} <= kinds
    assert withheld["season_drivers"] == 2 and not kinds & withheld.keys()


def test_une_version_qui_perd_des_courses_est_refusee(settings, github, public):
    past = TABLES["races"].filter(pl.col("year") == 2025)
    github.releases["v2026.23.1"] = edited(lambda t: t.update({"races": past}), "2026.23.1")
    load(settings, github)
    with pytest.raises(PublicationRejected, match=r"2026 \(0 courses au lieu de 23\)"):
        prepare_public(settings)
    assert PublicStore(settings).current() == public.manifest


def test_des_controles_en_echec_empechent_la_mise_en_ligne(settings, github, public):
    results = TABLES["races-race-results"].with_columns(pl.lit(1.0).alias("points"))
    github.releases["v2026.23.1"] = edited(lambda t: t.update({"races-race-results": results}), "2026.23.1")
    engine = load(settings, github)
    assert any(report.blocking for report in engine.check())
    with pytest.raises(PublicationRejected, match="contrôles en échec"):
        prepare_public(settings)
    assert PublicStore(settings).current() == public.manifest


def test_une_version_figee_sert_de_retour_arriere(settings, github, public):
    """Un accident du fournisseur ne retire aucune course en ligne ; une version figée, versionnée dans Git, le peut."""
    past = TABLES["races"].filter(pl.col("year") == 2025)
    older = edited(lambda t: t.update({"races": past}), "2025.24.0")
    github.releases = {"v2025.24.0": older, **github.releases}
    settings.pipeline["f1db"]["pinned"] = "v2025.24.0"
    engine = load(settings, github)
    assert engine.latest().tag == engine.bronze.current().tag == "v2025.24.0"
    result, _ = prepare_public(settings)
    assert result.is_new and result.manifest.seasons == [2025]
    assert result.manifest.sources[0].version == "2025.24.0"
    settings.pipeline["f1db"]["pinned"] = ""
    assert "2026.23.0 remplace 2025.24.0" in history_due(settings, "2026.23.0")


def test_une_nouvelle_version_ou_un_nouveau_moteur_est_a_traiter(settings, github, monkeypatch):
    assert "aucun export" in history_due(settings, VERSION)
    load(settings, github)
    authorize(settings, "f1db")
    prepare_public(settings)
    assert history_due(settings, VERSION) == ""
    assert "2027.1.0 remplace 2026.23.0" in history_due(settings, "2027.1.0")
    monkeypatch.setattr("corde.web_exports.public.__version__", "9.9.9")
    assert "moteur 9.9.9" in history_due(settings, VERSION)
