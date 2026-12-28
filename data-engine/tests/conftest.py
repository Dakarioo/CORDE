"""Outils partagés : horloge simulée et faux serveur HTTP. Aucun test par défaut ne touche au réseau."""

from __future__ import annotations

import gzip
import json
import random
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pytest

from corde.config import Settings
from corde.connectors.http import HttpClient
from corde.connectors.jolpica import RESOURCES
from corde.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def make_http(clock: FakeClock) -> Callable[..., HttpClient]:
    def build(handler: Callable[[httpx.Request], httpx.Response], **overrides) -> HttpClient:
        options = {
            "base_url": "https://api.test",
            "user_agent": "corde-tests/0",
            "rate_limits": ((1000, 1.0),),
            "timeout_s": 5.0,
            "max_attempts": 4,
            "backoff_base_s": 1.0,
            "backoff_cap_s": 60.0,
            "max_retry_after_s": 300.0,
        } | overrides
        return HttpClient(
            **options,
            transport=httpx.MockTransport(handler),
            clock=clock,
            sleep=clock.sleep,
            rng=random.Random(1),
        )

    return build


# --- Chaîne complète sur des réponses réelles réduites ------------------------------------------------

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
RACE_DATE = date(2026, 12, 6)
EVENT = "evt_20261206"
ABU_DHABI = FIXTURES / "abu_dhabi_2026"
SESSION_CODES = {"11432": "Q", "11436": "R"}


class FakeProviders:
    """Rejoue les réponses enregistrées. `alter` modifie une réponse, `fail` la remplace par une erreur."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.alter: dict[str, Callable] = {}
        self.fail: dict[str, httpx.Response] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        name = self._name(request)
        self.calls.append(name)
        if name in self.fail:
            return self.fail[name]
        path = ABU_DHABI / f"{name}.json.gz"
        if not path.exists():
            if name.startswith("jolpica"):  # saison pas encore commencée : listes vides, observé pour 2027
                table, collection = RESOURCES[name.split("-")[1]][1]
                frame = {"limit": "100", "offset": "0", "total": "0", table: {collection: []}}
                return httpx.Response(200, json={"MRData": frame})
            return httpx.Response(404, json={"detail": "No results found."})
        payload = json.loads(gzip.decompress(path.read_bytes()))
        if name in self.alter:
            payload = self.alter[name](payload)
        return httpx.Response(200, json=payload)

    @staticmethod
    def _name(request: httpx.Request) -> str:
        parts = request.url.path.strip("/").removesuffix(".json").split("/")
        if "openf1" in request.url.host:
            name = f"openf1-{parts[-1]}{FakeProviders._year(request.url.params.get('year', '2026'))}"
            if key := request.url.params.get("session_key"):
                name += f"-{SESSION_CODES.get(key, key)}"
                if car := request.url.params.get("driver_number"):
                    name += f"-{car}"
            return name
        alias = {"driverstandings": "driver_standings", "constructorstandings": "constructor_standings"}
        resource, season = alias.get(parts[-1], parts[-1]), FakeProviders._year(parts[2])
        if len(parts) == 4 and resource in ("results", "qualifying", "sprint"):
            resource = {"sprint": "season_sprints"}.get(resource, f"season_{resource}")
        suffix = "" if len(parts) < 5 or parts[3] == "23" else f"-round{parts[3]}"
        return f"jolpica-{resource}{suffix}{season}"

    @staticmethod
    def _year(season: str) -> str:
        return "" if season == "2026" else f"-{season}"


@dataclass
class Workshop:
    """Un moteur isolé dans un dossier temporaire, avec la vraie configuration."""

    settings: Settings
    providers: FakeProviders
    now: datetime = NOW

    def engine(self, **options) -> Engine:
        return Engine(
            self.settings,
            transport=httpx.MockTransport(self.providers),
            sleep=lambda _: None,
            now=lambda: self.now,
            **options,
        )

    def run(self, sessions: str = "QR", *, force: bool = False, **options):
        engine = self.engine(**options)
        engine.ingest(RACE_DATE, list(sessions), ["ANT", "RUS"], force=list(sessions) if force else ())
        engine.build()
        return engine.publish([EVENT])

    def published(self) -> dict[str, bytes]:
        root = self.settings.publication_dir
        return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def _settings(folder: Path) -> Settings:
    settings = Settings(root=ROOT, data_dir=folder / "data", publication_dir=folder / "publication")
    settings.pipeline["history"]["first_season"] = 2025  # seule saison passée dont l'extrait existe
    settings.pipeline["refresh"]["window_days"] = 5  # seul Abu Dhabi a un détail : le Qatar resterait introuvable
    # Chaque test part d'un registre fermé, même le jour où un accord réel sera consigné, et ouvre ce dont il a besoin.
    closed = {"public_redistribution": False, "authorization": None}
    for name, source in settings.sources.items():
        settings.sources[name] = source.model_copy(update=closed)
    return settings


@pytest.fixture(scope="session")
def built(tmp_path_factory: pytest.TempPathFactory) -> Workshop:
    """Publication de référence, construite une fois. Lecture seule : utiliser `workshop` pour la modifier."""
    workshop = Workshop(_settings(tmp_path_factory.mktemp("reference")), FakeProviders())
    workshop.run()
    return workshop


@pytest.fixture
def workshop(built: Workshop, tmp_path: Path) -> Workshop:
    """Copie modifiable de la publication de référence."""
    for name in ("data", "publication"):
        shutil.copytree(built.settings.data_dir.parent / name, tmp_path / name)
    return Workshop(_settings(tmp_path), FakeProviders())
