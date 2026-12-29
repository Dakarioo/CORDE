"""Client HTTP commun : rythme, reprises, délais et erreurs explicites.

Tout ce qui protège les fournisseurs est ici, pour qu'aucun connecteur ne puisse l'oublier.
"""

from __future__ import annotations

import json
import random
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class SourceError(Exception):
    """Erreur d'un fournisseur. `retryable` indique si relancer plus tard a un sens."""

    retryable = False

    def __init__(self, message: str, *, status: int | None = None, url: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.url = url


class AccessRestricted(SourceError):
    """401 ou 403 : accès réservé. Jamais réessayé, jamais contourné."""


class NotFound(SourceError):
    """404."""

    def __init__(self, message: str, *, body: bytes, status: int = 404, url: str | None = None) -> None:
        super().__init__(message, status=status, url=url)
        self.body = body


class RequestRejected(SourceError):
    """Autre 4xx : la requête est fautive, la répéter ne servirait à rien."""


class SourceUnavailable(SourceError):
    """Panne, délai dépassé ou quota épuisé après toutes les tentatives."""

    retryable = True


@dataclass(frozen=True)
class HttpResult:
    url: str
    status: int
    body: bytes
    headers: Mapping[str, str]
    attempts: int
    elapsed_ms: int
    problems: tuple[str, ...] = ()  # motif de chaque tentative ratée avant le succès

    def json(self) -> Any:
        return json.loads(self.body)


class RateLimiter:
    """Fenêtres glissantes : respecte toutes les limites à la fois (par seconde, par minute, par heure).

    `sent_ago` : ancienneté en secondes des envois déjà faits par les commandes précédentes, du plus ancien au plus
    récent. Sans elle, deux commandes de suite dépasseraient la limite.

    shortcut: rien n'est partagé entre deux dossiers de données ; passer à un compteur commun s'il faut un jour
    collecter dans plusieurs dossiers à la fois. Dans un même dossier, le verrou interdit deux collectes simultanées.
    """

    def __init__(
        self,
        limits: tuple[tuple[int, float], ...],
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        sent_ago: Sequence[float] = (),
    ) -> None:
        past = [clock() - age for age in sent_ago]
        self._windows = [(count, period, deque(past, maxlen=count)) for count, period in limits]
        self._clock = clock
        self._sleep = sleep

    def acquire(self) -> None:
        wait = max(
            (calls[0] + period - self._clock() for count, period, calls in self._windows if len(calls) == count),
            default=0.0,
        )
        if wait > 0:
            self._sleep(wait)
        now = self._clock()
        for _, _, calls in self._windows:
            calls.append(now)


def parse_retry_after(value: str | None, now: datetime | None = None) -> float | None:
    """`Retry-After` accepte un nombre de secondes ou une date HTTP."""
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        moment = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, (moment - (now or datetime.now(UTC))).total_seconds())


def _is_json(body: bytes) -> bool:
    try:
        json.loads(body)
    except ValueError:
        return False
    return True


class HttpClient:
    def __init__(
        self,
        *,
        base_url: str,
        user_agent: str,
        rate_limits: tuple[tuple[int, float], ...],
        timeout_s: float,
        max_attempts: int,
        backoff_base_s: float,
        backoff_cap_s: float,
        max_retry_after_s: float,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        rng: random.Random | None = None,
        sent_ago: Sequence[float] = (),
        token: str | None = None,
    ) -> None:
        """`token` : jeton facultatif. httpx ne le transmet pas à un autre domaine en cas de redirection."""
        self._base_url = base_url
        self._client = httpx.Client(
            headers={"User-Agent": user_agent, "Accept": "application/json"}
            | ({"Authorization": f"Bearer {token}"} if token else {}),
            timeout=httpx.Timeout(timeout_s, connect=10.0),
            transport=transport,
            follow_redirects=True,
        )
        self._limiter = RateLimiter(rate_limits, clock, sleep, sent_ago)
        self._max_attempts = max_attempts
        self._base = backoff_base_s
        self._cap = backoff_cap_s
        self._max_retry_after = max_retry_after_s
        self._clock = clock
        self._sleep = sleep
        self._rng = rng or random.Random()

    def close(self) -> None:
        self._client.close()

    def get(
        self,
        path: str,
        params: Mapping[str, str] | None = None,
        *,
        accept: str = "application/json",
        as_json: bool = True,
    ) -> HttpResult:
        """`as_json=False` : fichier binaire, dont l'appelant vérifie lui-même l'intégrité."""
        url = f"{self._base_url}{path}"
        started = self._clock()
        problems: list[str] = []
        for attempt in range(1, self._max_attempts + 1):
            self._limiter.acquire()
            retry_after: float | None = None
            try:
                response = self._client.get(url, params=dict(params or {}), headers={"Accept": accept})
            except httpx.TransportError as error:  # délai dépassé, DNS, connexion coupée
                problems.append(f"{type(error).__name__}: {error}")
            else:
                full_url = str(response.url)
                if response.is_success and as_json and not _is_json(response.content):
                    # Page de maintenance servie avec un code 200, réponse tronquée : à redemander.
                    problems.append(f"HTTP {response.status_code}, corps illisible")
                elif response.is_success:
                    return HttpResult(
                        url=full_url,
                        status=response.status_code,
                        body=response.content,
                        headers=response.headers,
                        attempts=attempt,
                        elapsed_ms=round((self._clock() - started) * 1000),
                        problems=tuple(problems),
                    )
                else:
                    self._raise_if_final(response, full_url)
                    problems.append(f"HTTP {response.status_code}")
                    retry_after = parse_retry_after(response.headers.get("Retry-After"))
            if attempt == self._max_attempts:
                break
            if retry_after is not None and retry_after > self._max_retry_after:
                raise SourceUnavailable(
                    f"{url} demande d'attendre {retry_after:.0f} s : relancer plus tard, Bronze garde l'acquis",
                    url=url,
                )
            self._sleep(self._delay(attempt, retry_after))
        raise SourceUnavailable(f"{url} : abandon après {self._max_attempts} tentatives ({problems[-1]})", url=url)

    def _delay(self, attempt: int, retry_after: float | None) -> float:
        """Backoff exponentiel à gigue complète ; `Retry-After` est un plancher, jamais raccourci."""
        backoff = self._rng.uniform(0, min(self._cap, self._base * 2 ** (attempt - 1)))
        return backoff if retry_after is None else retry_after + backoff

    @staticmethod
    def _raise_if_final(response: httpx.Response, url: str) -> None:
        status = response.status_code
        if status in RETRYABLE_STATUS:
            return
        excerpt = response.text[:200]
        if status in (401, 403):
            raise AccessRestricted(f"Accès refusé ({status}) : {excerpt}", status=status, url=url)
        if status == 404:
            raise NotFound(f"Ressource introuvable : {excerpt}", body=response.content, url=url)
        raise RequestRejected(f"Requête refusée ({status}) : {excerpt}", status=status, url=url)
