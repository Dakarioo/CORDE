"""Appels réels, exclus par défaut : `uv run pytest -m network`. Une requête par API, une version pour F1DB."""

import pytest
from conftest import NOW

from corde.config import Settings
from corde.ingestion.collect import Collector
from corde.ingestion.f1db import F1dbEngine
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


def test_la_derniere_version_de_f1db_respecte_toujours_son_contrat(tmp_path):
    """Archive, empreinte, schéma, licence relue et contrôles de saison, sur la version que le site prendrait."""
    settings = Settings.load().moved(data_dir=tmp_path / "data")
    engine = F1dbEngine(settings)
    stored = engine.collect()
    assert stored.meta["licence_text"] == settings.sources["f1db"].authorization.text_version
    assert len(engine.build()) >= 17
    assert not [report.subject for report in engine.check() if report.blocking]
