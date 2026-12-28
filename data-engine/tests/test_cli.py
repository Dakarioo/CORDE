"""Commandes : codes de sortie, journal, bilan, et rien d'écrit quand une autre commande tourne."""

import functools
import hashlib
import json
import tarfile
from datetime import timedelta

import httpx
import pytest
from conftest import EVENT, FakeProviders, Workshop, _settings

from corde import cli
from corde.config import Settings
from corde.storage.lock import exclusive


@pytest.fixture
def corde(workshop, monkeypatch, capsys):
    """Lance une commande dans l'atelier : vraie configuration, faux réseau, horloge simulée."""
    return _command(workshop, monkeypatch, capsys)


def _command(workshop, monkeypatch, capsys):
    real = cli.Engine
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    monkeypatch.setattr(Settings, "load", classmethod(lambda cls: workshop.settings))
    offline = functools.partial(
        real, transport=httpx.MockTransport(workshop.providers), sleep=lambda _: None, now=lambda: workshop.now
    )
    monkeypatch.setattr(cli, "Engine", offline)

    def run(*arguments):
        code = cli.main(list(arguments))
        output = capsys.readouterr()
        return code, output.out + output.err

    run.workshop = workshop
    return run


def latest(workshop):
    return json.loads((workshop.settings.report_dir / "latest.json").read_text(encoding="utf-8"))


def test_actualiser_ecrit_un_bilan_lisible_et_complet(corde):
    code, text = corde("refresh", "--season", "2026")
    assert code == 0
    assert "0 Grand(s) Prix à traiter" in text
    report = latest(corde.workshop)
    assert report["freshness"]["is_fresh"]
    assert report["run"]["layers"]["silver"]["records_read"] > 0
    assert report["publication"]["events"] == 1
    assert report["quality"][EVENT]["completeness_pct"] > 90
    assert report["sources"]["openf1"]["is_available"]
    assert report["last_runs"][-1]["command"] == "refresh"
    text = (corde.workshop.settings.report_dir / "latest.md").read_text(encoding="utf-8")
    for title in ("## Exécution", "## Sources", "## Qualité", "## Publication", "À JOUR"):
        assert title in text


def test_une_panne_se_lit_dans_le_code_de_sortie_et_dans_le_bilan(corde):
    workshop = corde.workshop
    before = workshop.published()
    workshop.providers.fail["jolpica-races"] = httpx.Response(503)
    workshop.now += timedelta(days=1)
    code, text = corde("refresh", "--season", "2026")
    assert code == 1
    assert "ÉCHEC (SourceUnavailable)" in text
    report = latest(workshop)
    assert not report["sources"]["jolpica"]["is_available"]
    assert report["sources"]["jolpica"]["errors"] == {"réseau": 1}
    assert "503" in report["run"]["errors"][0]
    assert workshop.published() == before


def test_le_resume_github_et_la_sortie_de_travail_sont_remplis(corde, tmp_path, monkeypatch):
    summary, output = tmp_path / "summary.md", tmp_path / "output"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    assert corde("due") == (0, "0 Grand(s) Prix à traiter d'après le calendrier publié\n")
    assert output.read_text(encoding="utf-8") == "due=false\n"
    assert corde("status")[0] == 0
    assert summary.read_text(encoding="utf-8").startswith("# CORDE : état des données")


def test_les_resultats_de_tests_entrent_dans_le_bilan(corde, tmp_path):
    results = tmp_path / "tests.xml"
    results.write_text(
        '<testsuites><testsuite tests="10" failures="1" errors="0" skipped="2" time="3.21"/></testsuites>',
        encoding="utf-8",
    )
    code, text = corde("status", "--tests", str(results))
    assert code == 0
    assert "7 réussis sur 10 en 3.2 s" in text


def test_une_seule_commande_ecrit_a_la_fois(corde):
    with exclusive(corde.workshop.settings.data_dir):
        code, text = corde("export")
        assert (code, "AlreadyRunning" in text) == (1, True)
        assert corde("freshness")[0] == 0  # lire reste possible


def test_recalculer_puis_revenir_en_arriere(corde):
    assert corde("export", "--from-bronze")[0] == 0
    current = corde.workshop.engine().releases.current().publication_id
    assert corde("rollback", current)[0] == 0
    code, text = corde("rollback", "inconnue")
    assert (code, "Publication inconnue" in text) == (1, True)


def test_le_rejeu_refuse_d_ecraser_les_donnees(corde, tmp_path):
    arguments = ("replay", "--race-date", "2026-12-06", "--as-of", "2026-12-28T13:00:00", "--into")
    assert corde(*arguments, str(corde.workshop.settings.data_dir))[0] == 1
    code, text = corde(*arguments, str(tmp_path / "rejeu"))
    assert (code, "Nouvelle publication" in text) == (0, True)


def test_un_grand_prix_cible_garde_la_seance_deja_en_ligne(corde):
    code, _ = corde("run", "--race-date", "2026-12-06", "--sessions", "Q", "--offline")
    assert code == 0
    [partition] = corde.workshop.engine().releases.current().partitions
    assert partition.sessions == ["Q", "R"]


def test_une_seance_inconnue_est_refusee(corde):
    with pytest.raises(SystemExit) as stopped:
        corde("run", "--race-date", "2026-12-06", "--sessions", "FP1")
    assert stopped.value.code == 2


def test_l_entretien_passe_par_la_ligne_de_commande(corde):
    code, text = corde("maintain")
    assert code == 0
    assert "Publication inchangée" in text


def test_le_plan_seul_ne_publie_rien(tmp_path, monkeypatch, capsys):
    workshop = Workshop(_settings(tmp_path), FakeProviders())
    corde = _command(workshop, monkeypatch, capsys)
    code, text = corde("refresh", "--season", "2026", "--dry-run")
    assert (code, workshop.published()) == (0, {})
    assert "à traiter" in text


def test_la_demonstration_se_rejoue_sans_reseau(corde):
    code, text = corde("demo", "--offline")
    assert code == 0
    assert "ANT     2       1:25.142  1:24.692  1:24.073  2       3" in text
    assert corde.workshop.providers.calls == []


def test_les_contrats_et_l_archive(corde, tmp_path):
    assert corde("contracts", "--check") == (0, "Contrats à jour\n")
    code, text = corde("archive")
    assert code == 0
    [path] = (corde.workshop.settings.data_dir / "archive").glob("*.tar.gz")
    with tarfile.open(path) as archive:
        assert {name.split("/")[0] for name in archive.getnames()} == {"bronze", "silver", "journal"}
    assert hashlib.sha256(path.read_bytes()).hexdigest() in text
