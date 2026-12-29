"""Droits de mise en ligne : registre, règle par fichier, exports autorisés et provenance déclarée.

Seule F1DB est autorisée aujourd'hui, par sa licence. Les accords donnés ici sont fictifs : ils servent à prouver que la
règle tient. La chaîne F1DB a ses propres tests dans `test_f1db.py`.
"""

import importlib.util
import json
import re
import shutil
from datetime import date

import pytest
from conftest import EVENT, ROOT, _settings
from pydantic import ValidationError

from corde.config import OWN_WORK, Authorization, Settings, SourceConfig
from corde.models.publication import FILE_KINDS
from corde.storage.lake import Lake
from corde.transformations.identity import IdentityMap
from corde.transformations.silver import build_season
from corde.web_exports.public import PublicStore
from corde.web_exports.release import PublicationRejected, ReleaseStore

ALL = ("results", "statistics", "laps", "telemetry")
PROOF = {
    "categories": ALL,
    "basis": "reply",
    "reference": "accord fictif, propre à ce test",
    "obtained_on": date(2026, 12, 28),
    "verified_by": "test automatique",
    "conditions": "usage non commercial, attribution",
}


def _rehearsal():
    spec = importlib.util.spec_from_file_location("rehearse_public", ROOT / "scripts" / "rehearse_public.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def jolpica(**update):
    """Source sans aucun accord, quel que soit le registre versionné."""
    closed = {"public_redistribution": False, "authorization": None}
    return Settings.load(ROOT).sources["jolpica"].model_dump() | closed | update


def grant(settings, **categories):
    """Accorde des catégories à des sources, comme le ferait `sources.toml` une fois complété."""
    for name, granted in categories.items():
        proof = Authorization(**PROOF | {"categories": granted})
        settings.sources[name] = settings.sources[name].model_copy(
            update={"public_redistribution": True, "authorization": proof}
        )


def providers(content):
    return {source["provider"] for source in content["provenance"]["sources"]}


def public_files(settings):
    """Fichiers réellement écrits dans l'ensemble autorisé, relus depuis le disque."""
    folder = PublicStore(settings).current_folder() / "v1"
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*.json")}


# --- Registre ---------------------------------------------------------------------------------------------


def test_seule_f1db_est_autorisee_dans_la_configuration_versionnee():
    """Seul test du moteur lié au contenu du registre. À réécrire dans le commit qui consigne un accord, pas avant."""
    settings = Settings.load(ROOT)
    assert settings.authorized_sources == ["f1db"]
    assert (settings.public_base, settings.can_publish_data) == ("f1db", False)
    assert not any(
        settings.may_publish(kind, {name}) for kind in FILE_KINDS for name in ("jolpica", "openf1") if kind != "metrics"
    )
    opened = {kind for kind in FILE_KINDS if settings.may_publish(kind, {"f1db"})}
    assert {settings.category_of(kind) for kind in opened} == {"results", "statistics", OWN_WORK}


def test_une_clause_de_licence_demande_le_texte_relu():
    """Sans réponse à relire, il faut savoir quel texte a été lu, pourquoi il suffit et ce qu'il ne couvre pas."""
    licence = PROOF | {
        "basis": "licence", "justification": "texte fictif, propre à ce test", "restrictions": "aucune, essai local",
        "text_version": "0" * 40,
    }  # fmt: skip
    assert Authorization(**licence).basis == "licence"
    for name in ("justification", "restrictions", "text_version"):
        with pytest.raises(ValidationError, match=name):
            Authorization(**licence | {name: None})
    with pytest.raises(ValidationError):
        Authorization(**licence | {"text_version": "v1"})


def test_un_interrupteur_sans_preuve_est_refuse():
    values = jolpica(public_redistribution=True)
    with pytest.raises(ValidationError, match="authorization"):
        SourceConfig(**values)
    for missing in PROOF:
        with pytest.raises(ValidationError):
            SourceConfig(**values | {"authorization": {k: v for k, v in PROOF.items() if k != missing}})
    with pytest.raises(ValidationError):
        SourceConfig(**values | {"authorization": PROOF | {"reference": ""}})
    assert SourceConfig(**values | {"authorization": PROOF}).allows("laps")


def test_une_preuve_sans_interrupteur_n_ouvre_rien():
    source = SourceConfig(**jolpica(authorization=PROOF))
    assert not any(source.allows(category) for category in ALL)


@pytest.mark.parametrize("category", ["tout", OWN_WORK])
def test_une_categorie_inconnue_arrete_le_chargement(tmp_path, category):
    shutil.copytree(ROOT / "config", tmp_path / "config")
    path = tmp_path / "config" / "sources.toml"
    text = _rehearsal().closed(path.read_text(encoding="utf-8"))
    assert "authorization]" not in re.sub("(?m)^#.*", "", text)
    text = text.replace("public_redistribution = false", "public_redistribution = true", 1)
    proof = f"""[jolpica.authorization]
categories = ["{category}"]
basis = "reply"
reference = "accord fictif, propre à ce test"
obtained_on = 2026-12-28
verified_by = "test automatique"
conditions = "usage non commercial"

[openf1]"""
    path.write_text(text.replace("[openf1]", proof), encoding="utf-8")
    with pytest.raises(ValueError, match="catégories inconnues"):
        _ = Settings.load(tmp_path).sources


def test_chaque_type_publie_a_une_seule_categorie():
    categories = Settings.load(ROOT).categories
    listed = [kind for category in categories.values() for kind in category["kinds"]]
    assert sorted(listed) == sorted(set(FILE_KINDS) - {"manifest"})
    assert set(categories) == {*ALL, OWN_WORK}


def test_un_fichier_demande_l_accord_de_toutes_ses_sources(tmp_path):
    settings = _settings(tmp_path)
    grant(settings, jolpica=ALL, openf1=("laps",))
    assert settings.may_publish("laps", {"jolpica", "openf1"})
    assert settings.may_publish("season", {"jolpica"})
    assert not settings.may_publish("race_results", {"jolpica", "openf1"})
    assert not settings.may_publish("lap_trace", {"openf1"})
    for kind, names in (("season", set()), ("inconnu", {"jolpica"}), ("season", {"jolpica", "inconnue"})):
        assert not settings.may_publish(kind, names)


# --- Exports autorisés ------------------------------------------------------------------------------------


def test_sans_accord_rien_n_est_prepare(workshop):
    before = workshop.published()
    with pytest.raises(PublicationRejected, match="Aucune source autorisée"):
        workshop.engine().publish_authorized()
    assert workshop.published() == before


def test_openf1_seul_ne_suffit_pas(workshop):
    grant(workshop.settings, openf1=ALL)
    with pytest.raises(PublicationRejected, match="Jolpica"):
        workshop.engine().publish_authorized()


def test_jolpica_seul_ne_laisse_rien_passer_d_openf1(workshop):
    grant(workshop.settings, jolpica=ALL)
    result, withheld = workshop.engine().publish_authorized()
    files = public_files(workshop.settings)
    assert result.manifest.partitions == []
    assert result.manifest.seasons == [2025, 2026]
    assert len(result.manifest.attribution) == 1
    for path, body in files.items():
        content = json.loads(body)
        assert path == "manifest.json" or providers(content) == {"jolpica"}, path
        # `metrics.json` : les définitions rédigées par CORDE nomment les sources, sans rien en reprendre.
        assert path == "metrics.json" or b"openf1" not in body.lower(), path
    assert withheld.keys() >= {"event", "laps", "sectors", "lap_trace", "telemetry_comparison", "race_results"}
    season = json.loads(files["seasons/2026/season.json"])
    assert season["driver_standings"][0]["points"] == 442.0
    assert all(event["sessions"] == [] for event in season["events"])
    performance = json.loads(files["seasons/2026/performance.json"])
    assert not any(value is not None for row in performance["drivers"] for value in row["relative_pace_pct"])
    assert not any(json.loads(body).get("profiles") for path, body in files.items() if path.startswith("circuits/cir_"))


def test_les_exports_sans_openf1_ne_dependent_d_aucune_de_ses_tables(workshop):
    """Même résultat, à l'octet près, quand les tables de Grand Prix n'existent pas du tout."""
    grant(workshop.settings, jolpica=ALL)
    workshop.engine().publish_authorized()
    expected = public_files(workshop.settings)
    for table in ("session", "lap", "stint", "telemetry_car", "provenance", "entry", "race_result"):
        shutil.rmtree(workshop.settings.silver_dir / table)
    workshop.engine().publish_authorized()
    found = public_files(workshop.settings)
    assert {path: body for path, body in found.items() if path != "manifest.json"} == {
        path: body for path, body in expected.items() if path != "manifest.json"
    }


def test_une_categorie_refusee_reste_dehors(workshop):
    grant(workshop.settings, jolpica=ALL, openf1=("results", "statistics", "laps"))
    result, withheld = workshop.engine().publish_authorized()
    assert set(withheld) == {"telemetry_index", "telemetry_comparison", "lap_trace"}
    assert [item.event_id for item in result.manifest.partitions] == [EVENT]
    kinds = {entry.kind for entry in result.manifest.files}
    assert not kinds & set(withheld)
    assert {"laps", "race_results", "event"} <= kinds


def test_tout_autorise_rend_la_publication_a_l_identique(workshop):
    grant(workshop.settings, jolpica=ALL, openf1=ALL)
    result, withheld = workshop.engine().publish_authorized()
    current = workshop.engine().releases.current()
    assert withheld == {}
    assert result.manifest.files == current.files
    assert result.manifest.partitions == current.partitions


def test_un_droit_retire_ne_laisse_aucun_reste(workshop):
    grant(workshop.settings, jolpica=ALL, openf1=ALL)
    workshop.engine().publish_authorized()
    grant(workshop.settings, jolpica=("results",), openf1=("results",))
    result, _ = workshop.engine().publish_authorized()
    categories = {workshop.settings.category_of(entry.kind) for entry in result.manifest.files}
    assert categories == {"results", OWN_WORK}
    assert [path.name for path in result.folder.parent.iterdir()] == [result.folder.name]


def test_un_historique_local_incomplet_n_appauvrit_pas_le_site(workshop):
    """Machine neuve, cache expiré : sans ce contrôle, un site de 91 Grands Prix n'en montrerait plus qu'un."""
    grant(workshop.settings, jolpica=ALL, openf1=ALL)
    workshop.engine().publish_authorized()
    before, releases = public_files(workshop.settings), workshop.engine().releases
    path = releases.current_folder() / "v1" / "manifest.json"
    manifest = json.loads(path.read_bytes())
    path.write_text(json.dumps(manifest | {"partitions": [], "seasons": [2026]}), encoding="utf-8")
    with pytest.raises(PublicationRejected, match=r"1 Grand\(s\) Prix, 1 saison\(s\) de plus"):
        workshop.engine().publish_authorized()
    assert public_files(workshop.settings) == before


def test_l_ensemble_refuse_un_fichier_glisse_sans_accord(workshop):
    grant(workshop.settings, jolpica=ALL)
    current = workshop.engine().releases
    [entry] = [item for item in current.current().files if item.path.endswith("R/laps.json")]
    laps = FILE_KINDS["laps"].model_validate_json((current.current_folder() / "v1" / entry.path).read_bytes())
    with pytest.raises(PublicationRejected, match="sans autorisation"):
        PublicStore(workshop.settings).publish({entry.path: laps}, [])
    assert PublicStore(workshop.settings).current() is None


def test_l_ensemble_autorise_ne_touche_pas_a_la_publication_complete(workshop):
    before = workshop.published()
    grant(workshop.settings, jolpica=ALL)
    workshop.engine().publish_authorized()
    after = workshop.published()
    assert {path: body for path, body in after.items() if not path.startswith("public/")} == before
    assert ReleaseStore(workshop.settings).current() is not None


def test_la_repetition_reste_dans_son_dossier(workshop, tmp_path, capsys):
    """Elle se sert d'accords fictifs : ni le registre, ni la publication, ni les vrais exports ne doivent bouger."""
    script = _rehearsal()
    before, folder = workshop.published(), tmp_path / "essai"
    script.rehearse({"jolpica": list(ALL)}, workshop.settings, folder)
    assert workshop.published() == before
    assert workshop.settings.authorized_sources == []
    assert (folder / "publication" / "public" / "current.json").exists()
    assert "RÉPÉTITION" in (folder / "config" / "sources.toml").read_text(encoding="utf-8")
    assert "Répétition" in capsys.readouterr().out


# --- Provenance -------------------------------------------------------------------------------------------


def test_les_tables_de_saison_ne_contiennent_aucune_valeur_d_openf1(workshop):
    """Condition de la publication sans OpenF1 : ses séances ne servent qu'à la table de correspondance."""
    engine = workshop.engine()
    raw = engine.pipeline.load_season(2026).raw
    identity = IdentityMap(workshop.settings.identity_overrides)
    with_openf1, without = (
        build_season(2026, raw, identity),
        build_season(2026, raw | {"openf1_sessions": []}, identity),
    )
    assert with_openf1.keys() == without.keys()
    assert [name for name in with_openf1 if not with_openf1[name].equals(without[name])] == ["xref"]


def test_chaque_fichier_declare_les_fournisseurs_dont_il_se_sert(built):
    folder = built.engine().releases.current_folder() / "v1"
    declared = {
        path.relative_to(folder).as_posix(): providers(json.loads(path.read_bytes()))
        for path in folder.rglob("*.json")
        if path.name != "manifest.json"
    }
    official = ("season", "drivers", "constructors", "results")
    measured = ("performance", "teammates", "strategies")
    for name in official:
        assert declared[f"seasons/2026/{name}.json"] == {"jolpica"}, name
    for name in measured:
        assert declared[f"seasons/2026/{name}.json"] == {"jolpica", "openf1"}, name
        assert declared.get(f"seasons/2025/{name}.json", {"jolpica"}) == {"jolpica"}, name  # aucun détail chargé
    for name in ("seasons", "drivers", "constructors", "circuits"):
        assert declared[f"{name}/index.json"] == {"jolpica"}, name
    assert declared["history/trends.json"] == {"jolpica", "openf1"}
    assert declared["circuits/cir_yas_marina.json"] == {"jolpica", "openf1"}
    assert declared["circuits/cir_monza.json"] == {"jolpica"}


# --- Chaîne d'actualisation -------------------------------------------------------------------------------


def test_une_actualisation_sans_silver_est_refusee_puis_se_repare(workshop):
    """GitHub Actions repart d'un cache. Sans ce contrôle, le rythme des anciens Grands Prix disparaîtrait."""
    before = workshop.published()
    shutil.rmtree(workshop.settings.silver_dir)
    engine = workshop.engine()
    data, _ = engine.plan(2026)
    done = engine.refresh(data, [])
    assert "Détail absent de Silver" in done.failures[0]
    assert done.results == []
    assert workshop.published() == before
    assert not workshop.engine(offline=True).export(from_bronze=True).is_new
    assert Lake(workshop.settings.silver_dir).files("session")
