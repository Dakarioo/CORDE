"""Chaque connecteur traduit les bizarreries de son fournisseur, relevées lors de l'audit du 28/12/2026."""

import json
from datetime import UTC, datetime
from urllib.parse import parse_qsl

import httpx
import pytest

from corde.connectors.http import NotFound, RequestRejected
from corde.connectors.jolpica import JolpicaConnector
from corde.connectors.openf1 import OpenF1Connector


def test_openf1_traite_l_absence_de_resultat_comme_une_liste_vide(make_http):
    http = make_http(lambda _: httpx.Response(404, json={"detail": "No results found."}))
    connector = OpenF1Connector(http)
    result = connector.send(connector.request("sessions", year=2022))
    assert connector.records("sessions", json.loads(result.body)) == []
    assert result.status == 404


def test_openf1_ne_masque_pas_un_autre_404(make_http):
    connector = OpenF1Connector(make_http(lambda _: httpx.Response(404, text="<html>")))
    with pytest.raises(NotFound):
        connector.send(connector.request("laps", session_key=1))


def test_openf1_refuse_un_endpoint_inconnu_au_lieu_de_le_croire_vide(make_http):
    connector = OpenF1Connector(make_http(lambda _: httpx.Response(200, json=[])))
    with pytest.raises(ValueError, match="lapz"):
        connector.request("lapz", session_key=1)


def test_openf1_borne_la_telemetrie_dans_le_temps(make_http):
    seen = []
    connector = OpenF1Connector(make_http(lambda r: seen.append(r.url.query) or httpx.Response(200, json=[])))
    start = datetime(2026, 12, 5, 15, 6, 3, 425000, tzinfo=UTC)
    connector.send(connector.request("car_data", session_key=11432, driver_number=12, since=start, until=start))
    decoded = parse_qsl(seen[0].decode())
    assert ("date>", "2026-12-05T15:06:03.425+00:00") in decoded
    assert ("date<", "2026-12-05T15:06:03.425+00:00") in decoded


def test_openf1_exige_un_fuseau_horaire(make_http):
    connector = OpenF1Connector(make_http(lambda _: httpx.Response(200, json=[])))
    with pytest.raises(ValueError, match="fuseau"):
        connector.request("car_data", session_key=1, since=datetime(2026, 12, 5))  # noqa: DTZ001


def jolpica_laps(offset: int, total: int) -> dict:
    return {
        "MRData": {
            "limit": "100",
            "offset": str(offset),
            "total": str(total),
            "RaceTable": {
                "Races": [
                    {"Laps": [{"number": "5", "Timings": [{"driverId": "x", "position": "1", "time": "1:30.000"}]}]}
                ]
            },
        }
    }


def test_jolpica_enchaine_les_pages_jusqu_au_total(make_http):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=jolpica_laps(int(request.url.params["offset"]), 250))

    connector = JolpicaConnector(make_http(handler))
    request = connector.request("laps", season=2026, round=23)
    offsets = []
    while request:
        payload = json.loads(connector.send(request).body)
        offsets.append(payload["MRData"]["offset"])
        request = connector.next_page(request, payload)
    assert offsets == ["0", "100", "200"]


def test_jolpica_aplatit_les_tours(make_http):
    connector = JolpicaConnector(make_http(lambda _: httpx.Response(200)))
    assert connector.records("laps", jolpica_laps(0, 1)) == [
        {"number": "5", "driverId": "x", "position": "1", "time": "1:30.000"}
    ]


def test_jolpica_signale_une_structure_inconnue(make_http):
    connector = JolpicaConnector(make_http(lambda _: httpx.Response(200)))
    with pytest.raises(RequestRejected, match="inattendue"):
        connector.records("results", {"detail": "autre chose"})


def test_deux_requetes_differentes_n_ont_jamais_le_meme_emplacement(make_http):
    connector = OpenF1Connector(make_http(lambda _: httpx.Response(200, json=[])))
    first = connector.request("laps", session_key=1, driver_number=11)
    second = connector.request("laps", session_key=11, driver_number=1)
    assert first.slug != second.slug
    assert first.slug == connector.request("laps", session_key=1, driver_number=11).slug
