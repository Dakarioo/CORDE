"""Bronze et collecte : rien n'est perdu, rien n'est redemandé pour rien, rien n'est dupliqué."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from corde.connectors.http import SourceUnavailable
from corde.connectors.jolpica import JolpicaConnector
from corde.connectors.openf1 import OpenF1Connector
from corde.ingestion.collect import Collector, IncompletePages, MissingOffline
from corde.ingestion.journal import Journal
from corde.models.raw import SchemaChanged, inspect_schema
from corde.storage.bronze import BronzeStore

WEATHER = {
    "date": "2026-12-06T13:00:00+00:00", "session_key": 1, "meeting_key": 1, "rainfall": 0, "pressure": 1014.1,
    "wind_speed": 0.9, "humidity": 64.1, "wind_direction": 109, "track_temperature": 32.6, "air_temperature": 26.8,
}  # fmt: skip
HOUR = timedelta(hours=1)


class Bench:
    """Un collecteur complet branché sur un faux serveur, avec un calendrier que le test avance."""

    def __init__(self, tmp_path, make_http, handler, **options):
        self.moment = datetime(2026, 12, 7, 12, tzinfo=UTC)
        self.calls = []

        def counted(request):
            self.calls.append(str(request.url))
            return handler(request)

        http = make_http(counted, max_attempts=2)
        self.root = tmp_path / "bronze"
        self.journal = Journal(tmp_path / "journal")
        self.collector = Collector(
            {"openf1": OpenF1Connector(http), "jolpica": JolpicaConnector(http)},
            BronzeStore(self.root),
            self.journal,
            {"openf1": "CC", "jolpica": "CC"},
            now=lambda: self.moment,
            **options,
        )

    def bodies(self):
        return sorted(self.root.rglob("*.json.gz"))


def test_une_reponse_en_cache_n_est_pas_redemandee(tmp_path, make_http):
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[WEATHER]))
    first = bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    second = bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    assert first.records == second.records == [WEATHER]
    assert len(bench.calls) == 1


def test_un_contenu_inchange_ne_cree_pas_de_nouvelle_version(tmp_path, make_http):
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[WEATHER]))
    first = bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    bench.moment += 2 * HOUR
    second = bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    assert len(bench.calls) == 2
    assert len(bench.bodies()) == 1
    assert second.collected_at == first.collected_at
    assert second.checked_at == first.checked_at + 2 * HOUR


def test_une_correction_du_fournisseur_conserve_l_ancienne_version(tmp_path, make_http):
    versions = [[WEATHER], [WEATHER | {"air_temperature": 27.0}]]
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=versions.pop(0)))
    bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    bench.moment += 2 * HOUR
    latest = bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    assert latest.records[0]["air_temperature"] == 27.0
    assert len(bench.bodies()) == 2


def test_la_reprise_ne_redemande_que_les_pages_manquantes(tmp_path, make_http):
    outage = {"active": True}

    def handler(request):
        offset = int(request.url.params["offset"])
        if offset == 200 and outage["active"]:
            return httpx.Response(503)
        timings = [{"driverId": f"d{offset + i}", "position": "1", "time": "1:30.000"} for i in range(100)]
        data = {"limit": "100", "offset": str(offset), "total": "300"}
        return httpx.Response(
            200, json={"MRData": data | {"RaceTable": {"Races": [{"Laps": [{"number": "1", "Timings": timings}]}]}}}
        )

    bench = Bench(tmp_path, make_http, handler)
    with pytest.raises(SourceUnavailable):
        bench.collector.collect("jolpica", "laps", ttl=HOUR, season=2026, round=23)
    outage["active"] = False
    bench.calls.clear()
    result = bench.collector.collect("jolpica", "laps", ttl=HOUR, season=2026, round=23)
    assert len(bench.calls) == 1
    assert len({row["driverId"] for row in result.records}) == 300
    assert bench.journal.outcomes["failed"] == 1


def test_des_pages_incoherentes_sont_refusees(tmp_path, make_http):
    def handler(request):
        offset = int(request.url.params["offset"])
        data = {"limit": "100", "offset": str(offset), "total": "150"}
        timings = [{"driverId": f"d{offset + i}", "position": "1", "time": "1:30.000"} for i in range(100)]
        table = {"Races": [{"Laps": [{"number": "1", "Timings": timings}]}]}
        return httpx.Response(200, json={"MRData": data | {"RaceTable": table}})

    bench = Bench(tmp_path, make_http, handler)
    with pytest.raises(IncompletePages, match="200 reçus pour 150"):
        bench.collector.collect("jolpica", "laps", ttl=HOUR, season=2026, round=23)


def test_le_mode_hors_ligne_n_appelle_jamais_le_reseau(tmp_path, make_http):
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[WEATHER]), offline=True)
    with pytest.raises(MissingOffline):
        bench.collector.collect("openf1", "weather", ttl=None, session_key=1)
    assert bench.calls == []


def test_un_champ_disparu_bloque_la_collecte(tmp_path, make_http):
    broken = {key: value for key, value in WEATHER.items() if key != "track_temperature"}
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[broken]))
    with pytest.raises(SchemaChanged, match="track_temperature"):
        bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    assert len(bench.bodies()) == 1  # la réponse fautive reste disponible pour le diagnostic


def test_un_champ_ajoute_est_signale_sans_bloquer():
    report = inspect_schema("openf1", "weather", [WEATHER | {"uv_index": 7}])
    assert report.notes == ["champ ajouté : uv_index"]
    assert not report.broken


def test_un_nombre_devenu_texte_est_un_changement_de_type():
    assert "pressure" in inspect_schema("openf1", "weather", [WEATHER | {"pressure": "1014.1"}]).broken


def test_un_fichier_bronze_altere_est_detecte(tmp_path, make_http):
    import gzip

    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[WEATHER]))
    bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    bench.bodies()[0].write_bytes(gzip.compress(json.dumps([]).encode()))
    with pytest.raises(ValueError, match="altéré"):
        bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)


# --- Suivi des chargements, forçage, rejeu ---------------------------------------------------------------


def loads(bench):
    return [(load.status, load.records_read, load.records_written) for load in bench.journal.loads]


def test_chaque_chargement_est_consigne_avec_son_issue(tmp_path, make_http):
    answers = [[WEATHER], [WEATHER], [WEATHER, WEATHER | {"date": "2026-12-06T13:01:00+00:00"}]]
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=answers.pop(0)))
    for _ in range(4):
        bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
        bench.moment += 40 * timedelta(minutes=1)
    # Première collecte, relecture du cache, réponse identique, relecture du cache.
    assert loads(bench) == [("loaded", 1, 1), ("cached", 1, 0), ("unchanged", 1, 0), ("cached", 1, 0)]
    bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    assert loads(bench)[-1] == ("loaded", 2, 2)
    first, *_, last = bench.journal.loads
    assert (first.layer, first.source, first.entity) == ("bronze", "openf1", "weather")
    assert first.checksum != last.checksum
    assert first.source_version == last.source_version != ""
    [path] = (tmp_path / "journal").glob("loads-*.jsonl")
    entry = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert entry.keys() >= {
        "run_id", "source", "entity", "started_at", "finished_at", "status", "records_read", "records_written",
        "records_updated", "records_rejected", "source_version", "checksum", "error_message",
    }  # fmt: skip


def test_un_echec_est_consigne_avec_son_message(tmp_path, make_http):
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(503))
    with pytest.raises(SourceUnavailable):
        bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    [load] = bench.journal.loads
    assert (load.status, load.records_written) == ("failed", 0)
    assert "503" in load.error_message


def test_le_forcage_ignore_le_cache_d_une_seule_demande(tmp_path, make_http):
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[WEATHER]))
    bench.collector.collect("openf1", "weather", ttl=None, session_key=1)
    bench.collector.collect("openf1", "weather", ttl=None, session_key=1, force=True)
    bench.collector.collect("openf1", "weather", ttl=None, session_key=1)
    assert len(bench.calls) == 2


def test_le_rejeu_lit_la_version_connue_a_cette_date(tmp_path, make_http):
    versions = [[WEATHER], [WEATHER | {"air_temperature": 27.0}]]
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=versions.pop(0)))
    before = bench.moment
    bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    bench.moment += 2 * HOUR
    bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    past = Bench(tmp_path, make_http, lambda _: httpx.Response(500), as_of=before + HOUR)
    assert past.collector.collect("openf1", "weather", ttl=HOUR, session_key=1).records == [WEATHER]
    assert past.calls == []
    earlier = Bench(tmp_path, make_http, lambda _: httpx.Response(500), as_of=before - HOUR)
    with pytest.raises(MissingOffline):
        earlier.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)


def test_la_verification_de_bronze_designe_le_fichier_abime(tmp_path, make_http):
    bench = Bench(tmp_path, make_http, lambda _: httpx.Response(200, json=[WEATHER]))
    bench.collector.collect("openf1", "weather", ttl=HOUR, session_key=1)
    assert bench.collector.verify_bronze() == []
    [body] = bench.bodies()
    body.write_bytes(body.read_bytes()[:-12])
    assert bench.collector.verify_bronze() == [body.relative_to(bench.root).as_posix()]
