"""Appels réels, exclus par défaut : `uv run pytest -m network`. Deux requêtes, une par fournisseur."""

import pytest
from conftest import NOW

from corde.config import Settings
from corde.ingestion.collect import Collector
from corde.ingestion.journal import Journal

pytestmark = pytest.mark.network


@pytest.fixture
def collector(tmp_path):
    settings = Settings(Settings.load().root, tmp_path / "data", tmp_path / "publication")
    return Collector.from_settings(settings, Journal(settings.journal_dir), now=lambda: NOW)


def test_jolpica_respecte_toujours_son_contrat(collector):
    results = collector.collect("jolpica", "results", ttl=None, season=2026, round=23).records
    assert len(results) == 22
    assert results[0]["positionText"] == "1"


def test_openf1_respecte_toujours_son_contrat(collector):
    drivers = collector.collect("openf1", "drivers", ttl=None, session_key=11436).records
    assert len(drivers) == 22
