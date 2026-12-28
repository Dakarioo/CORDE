"""Le client protège les fournisseurs : rythme, attente demandée, abandon explicite."""

from datetime import UTC, datetime

import httpx
import pytest

from corde.connectors.http import (
    AccessRestricted,
    RateLimiter,
    RequestRejected,
    SourceUnavailable,
    parse_retry_after,
)


def replies(*responses):
    """Joue les réponses dans l'ordre et compte les appels."""
    queue = list(responses)
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    return handler, calls


def test_reprend_apres_une_panne_passagere(make_http):
    handler, calls = replies(httpx.Response(503), httpx.ConnectTimeout("lent"), httpx.Response(200, json=[1]))
    result = make_http(handler).get("/laps")
    assert result.status == 200
    assert result.attempts == 3
    assert len(calls) == 3


def test_attend_au_moins_la_duree_demandee_par_retry_after(make_http, clock):
    handler, _ = replies(httpx.Response(429, headers={"Retry-After": "42"}), httpx.Response(200, json=[]))
    make_http(handler).get("/laps")
    assert clock.sleeps[0] >= 42


def test_abandonne_si_l_attente_demandee_est_trop_longue(make_http, clock):
    handler, calls = replies(httpx.Response(429, headers={"Retry-After": "3600"}))
    with pytest.raises(SourceUnavailable, match="3600"):
        make_http(handler).get("/laps")
    assert len(calls) == 1
    assert clock.sleeps == []


def test_le_backoff_grandit_et_reste_borne(make_http, clock):
    handler, _ = replies(*[httpx.Response(500)] * 8)
    with pytest.raises(SourceUnavailable, match="8 tentatives"):
        make_http(handler, max_attempts=8, backoff_cap_s=10).get("/laps")
    assert len(clock.sleeps) == 7
    for attempt, pause in enumerate(clock.sleeps):
        assert 0 <= pause <= min(10, 2**attempt)


@pytest.mark.parametrize("status", [401, 403])
def test_un_acces_reserve_n_est_jamais_reessaye(make_http, status):
    handler, calls = replies(httpx.Response(status, text="réservé"))
    with pytest.raises(AccessRestricted):
        make_http(handler).get("/laps")
    assert len(calls) == 1


def test_une_requete_fautive_n_est_pas_reessayee(make_http):
    handler, calls = replies(httpx.Response(422, json={"detail": "too much data"}))
    with pytest.raises(RequestRejected, match="too much data"):
        make_http(handler).get("/car_data")
    assert len(calls) == 1


def test_le_rythme_respecte_chaque_fenetre(clock):
    limiter = RateLimiter(((2, 1.0), (5, 60.0)), clock, clock.sleep)
    moments = []
    for _ in range(11):
        limiter.acquire()
        moments.append(clock.now)
    for count, period in ((2, 1.0), (5, 60.0)):
        for first, later in zip(moments, moments[count:], strict=False):
            assert later - first >= period


def test_retry_after_accepte_une_date_http():
    now = datetime(2026, 12, 28, 12, 0, 0, tzinfo=UTC)
    assert parse_retry_after("Mon, 28 Dec 2026 12:00:30 GMT", now) == 30
    assert parse_retry_after("bientôt", now) is None


def test_une_reponse_200_illisible_est_reessayee(make_http):
    """Une page d'erreur HTML servie en 200, ou un corps coupé, n'est pas une donnée."""
    answers = [httpx.Response(200, text="<html>Bad gateway</html>"), httpx.Response(200, json=[1])]
    result = make_http(lambda _: answers.pop(0)).get("/x", {})
    assert (result.attempts, result.body) == (2, b"[1]")
    assert result.problems == ("HTTP 200, corps illisible",)
