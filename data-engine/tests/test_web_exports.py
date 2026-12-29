"""Fichiers destinés au site : cohérence entre eux, compatibilité, lecture sous un sous-chemin GitHub Pages."""

import functools
import http.server
import json
import threading
import urllib.request

import pytest
from conftest import EVENT

from corde.models.publication import FILE_KINDS, LapTraceFile, Manifest
from corde.web_exports.release import PublicationRejected

EVENT_FOLDER = f"seasons/2026/{EVENT}"


def published(workshop):
    folder = workshop.engine().releases.current_folder() / "v1"
    return {path.relative_to(folder).as_posix(): json.loads(path.read_bytes()) for path in folder.rglob("*.json")}


@pytest.fixture(scope="module")
def site(built):
    return published(built)


def test_l_arborescence_couvre_ce_que_le_site_doit_lire(site):
    expected = {
        "manifest.json", "metrics.json", "seasons/index.json", "drivers/index.json", "constructors/index.json",
        "circuits/index.json", "circuits/cir_yas_marina.json",
        *(f"seasons/{year}/{name}.json" for year in (2025, 2026)
          for name in ("season", "drivers", "constructors", "results")),
        f"{EVENT_FOLDER}/event.json", f"{EVENT_FOLDER}/R/strategy.json", f"{EVENT_FOLDER}/Q/telemetry.json",
        *(f"{EVENT_FOLDER}/{code}/{name}.json" for code in "QR" for name in ("results", "laps", "sectors")),
        *(f"{EVENT_FOLDER}/Q/telemetry/{name}.json" for name in ("index", "drv_antonelli", "drv_russell")),
        f"{EVENT_FOLDER}/R/pace.json", f"{EVENT_FOLDER}/R/stints.json", "history/trends.json",
        *(f"seasons/{year}/{name}.json" for year in (2025, 2026)
          for name in ("performance", "teammates", "strategies")),
    }  # fmt: skip
    assert expected <= site.keys()


def _identifiers(value, key=None):
    """Tous les identifiants `drv_…`, `con_…`, `cir_…` d'un fichier, où qu'ils soient."""
    if isinstance(value, dict):
        for name, item in value.items():
            yield from _identifiers(item, name)
    elif isinstance(value, list):
        for item in value:
            yield from _identifiers(item, key)
    elif isinstance(value, str) and value[:4] in ("drv_", "con_", "cir_"):
        yield value


def test_chaque_identifiant_cite_existe_dans_un_index(site):
    known = {row["driver_id"] for row in site["drivers/index.json"]["drivers"]}
    known |= {row["constructor_id"] for row in site["constructors/index.json"]["constructors"]}
    known |= {row["circuit_id"] for row in site["circuits/index.json"]["circuits"]}
    for path, content in site.items():
        assert set(_identifiers(content)) - known == set(), path


def test_le_manifeste_decrit_exactement_les_fichiers(site):
    manifest = Manifest.model_validate(site["manifest.json"])
    assert {entry.path for entry in manifest.files} == site.keys() - {"manifest.json"}
    assert manifest.seasons == [2025, 2026]
    assert max(entry.gzip_bytes for entry in manifest.files) < 250_000


def test_aucune_donnee_brute_ne_sort(site):
    """Ni télémétrie complète, ni messages de la direction de course, ni clés de fournisseur."""
    text = json.dumps(site, ensure_ascii=False)
    for word in ("session_key", "meeting_key", "driver_number", "TRACK LIMITS", "raw_value"):
        assert word not in text


def test_un_trace_reduit_garde_les_extremes_et_annonce_son_erreur(site, built):
    trace = LapTraceFile.model_validate(site[f"{EVENT_FOLDER}/Q/telemetry/drv_antonelli.json"])
    columns = [getattr(trace, name) for name in ("position", "distance_m", "speed_kmh", "throttle_pct", "gear", "x")]
    assert {len(column) for column in columns} == {len(trace.at_ms)} == {trace.reduction.kept}
    assert (trace.at_ms[0], trace.at_ms[-1]) == (0, trace.lap_time_ms)
    assert (trace.position[0], trace.position[-1]) == (0, 1)
    assert (max(trace.speed_kmh), min(trace.speed_kmh)) == (trace.profile.top_speed_kmh, trace.profile.min_speed_kmh)
    assert trace.reduction.kept < trace.reduction.received
    assert trace.reduction.max_speed_error_kmh <= built.settings.pipeline["telemetry"]["trace_speed_tolerance_kmh"]
    assert trace.gaps == [(7268, 9187)]  # trou réel d'OpenF1 pendant ce tour


# --- Générations successives ------------------------------------------------------------------------------


def _downgrade(workshop):
    """Remplace la publication par l'équivalent de ce que la phase 01 produisait : contrat 1.0.0, sans catalogue."""
    store = workshop.engine().releases
    folder = store.current_folder() / "v1"
    legacy = {"season", "event", "qualifying_results", "race_results", "laps", "telemetry_comparison"}
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for entry in list(manifest["files"]):
        path = folder / entry["path"]
        content = json.loads(path.read_bytes())
        if content["kind"] not in legacy or "2025" in entry["path"]:
            path.unlink()
            manifest["files"].remove(entry)
            continue
        content["schema_version"] = "1.0.0"
        if content["kind"] == "event":
            del content["quality"]["completeness_pct"]
        if content["kind"] == "season":
            for event in content["events"]:
                del event["qualifying_start_utc"]
        path.write_text(json.dumps(content), encoding="utf-8")
    manifest |= {"schema_version": "1.0.0"}
    del manifest["seasons"], manifest["previous_publication_id"]
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return store


def test_une_publication_de_la_phase_01_reste_lisible_et_se_complete(workshop):
    store = _downgrade(workshop)
    assert store.current().schema_version == "1.0.0"
    engine = workshop.engine()
    data, _ = engine.plan(2026)
    [result] = engine.refresh(data, []).results
    assert result.is_new
    assert (result.manifest.schema_version, result.manifest.seasons) == ("1.3.0", [2025, 2026])
    kept = json.loads((result.folder / "v1" / EVENT_FOLDER / "event.json").read_bytes())
    assert kept["schema_version"] == "1.0.0"  # repris tel quel : son contrat est toujours valide


def test_une_publication_au_contrat_1_1_0_reste_valide(site):
    """Les champs et fichiers de la phase 03 sont tous facultatifs : un site déjà en ligne n'est pas à refaire."""
    added = {
        "strategy": lambda content: [
            driver.pop(name) for driver in content["drivers"]
            for name in ("stop_laps", "neutralised_stops", "places_vs_expected", "relative_pace_pct")
        ],
        "lap_trace": lambda content: (content.pop("session"), content["reduction"].pop("max_time_error_ms")),
        "circuit": lambda content: content.pop("profiles"),
    }  # fmt: skip
    seen = set()
    for path, content in json.loads(json.dumps(site)).items():
        if content["kind"] in added:
            added[content["kind"]](content)
            FILE_KINDS[content["kind"]].model_validate(content | {"schema_version": "1.1.0"})
            seen.add(content["kind"])
        assert path and content["schema_version"] == "1.3.0"
    assert seen == added.keys()


def test_perdre_une_saison_est_refuse(workshop):
    workshop.settings.pipeline["history"]["first_season"] = 2026
    for path in workshop.settings.silver_dir.rglob("season=2025"):
        for file in path.rglob("*.parquet"):
            file.unlink()
    before = workshop.published()
    engine = workshop.engine()
    engine.build()
    with pytest.raises(PublicationRejected, match="2025"):
        engine.publish([])
    assert workshop.published() == before


def test_un_catalogue_qui_contredit_le_manifeste_est_refuse(workshop):
    store = workshop.engine().releases
    path = "seasons/2026/season.json"
    body = json.loads((store.current_folder() / "v1" / path).read_bytes())
    for event in body["events"]:
        event["sessions"] = []
    with pytest.raises(PublicationRejected, match="mêmes séances"):
        store.publish({path: FILE_KINDS["season"].model_validate(body)}, [])


# --- GitHub Pages ------------------------------------------------------------------------------------------


@pytest.fixture
def pages(built, tmp_path):
    """Sert la publication comme GitHub Pages : sous `/CORDE/data/`, sans aucun traitement côté serveur."""
    import shutil

    shutil.copytree(built.engine().releases.current_folder() / "v1", tmp_path / "CORDE" / "data" / "v1")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/CORDE/data/v1/"
    server.shutdown()
    server.server_close()


def test_le_site_se_lit_en_entier_depuis_un_sous_chemin(pages):
    """Parcours d'un visiteur : manifeste, puis chaque fichier par son chemin relatif et sa version."""
    import hashlib

    def read(path):
        with urllib.request.urlopen(pages + path, timeout=5) as response:
            assert response.headers.get_content_type() == "application/json"
            return response.read()

    manifest = json.loads(read("manifest.json"))
    for entry in manifest["files"]:
        assert not entry["path"].startswith(("/", "http"))
        assert hashlib.sha256(read(f"{entry['path']}?v={entry['version']}")).hexdigest() == entry["sha256"]


def test_aucun_chemin_absolu_ni_nom_reserve_dans_les_fichiers(site):
    """GitHub Pages passe par Jekyll, qui ignore les noms commençant par un tiret bas."""
    for path in site:
        assert not any(part.startswith(("_", ".")) for part in path.split("/"))
        assert path == path.lower() or "/Q" in path or "/R" in path  # serveur sensible à la casse
