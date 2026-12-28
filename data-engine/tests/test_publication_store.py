"""Conservation de la publication dans une Release GitHub, avec un faux `gh` qui écrit dans un dossier."""

import importlib.util
import shutil
from datetime import timedelta
from pathlib import Path

import pytest
from conftest import NOW, ROOT

_spec = importlib.util.spec_from_file_location("publication_store", ROOT / "scripts" / "publication_store.py")
store = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(store)


class FakeGh:
    def __init__(self, release: Path) -> None:
        self.release = release
        self.broken: str | None = None
        self.tags: set[str] = set()

    def __call__(self, *arguments: str) -> str:
        action = arguments[0] if arguments[0] == "api" else arguments[1]
        if action == self.broken:
            raise store.GhError("HTTP 502: Bad Gateway")
        if action == "api":
            if not self.release.exists():
                raise store.GhError("gh: Not Found (HTTP 404)")
        elif action == "create":
            self.tags.add(arguments[2])
            self.release.mkdir()
        elif action == "view":
            return "\n".join(path.name for path in self.release.iterdir())
        elif action == "upload":
            shutil.copy(arguments[3], self.release)
        elif action == "download":
            shutil.copy(self.release / arguments[4], arguments[6])
        elif action == "delete-asset":
            (self.release / arguments[3]).unlink()
        return ""


@pytest.fixture
def gh(tmp_path):
    return FakeGh(tmp_path / "release")


def test_la_publication_revient_identique(built, tmp_path, gh):
    folder, target = built.settings.publication_dir, tmp_path / "copie"
    assert "première exécution" in store.restore(target, gh)
    store.save(folder, gh)
    store.restore(target, gh)
    for path in (item for item in folder.rglob("*") if item.is_file()):
        assert (target / path.relative_to(folder)).read_bytes() == path.read_bytes()


def test_la_plus_recente_est_reprise_et_les_anciennes_sont_retirees(built, tmp_path, gh):
    for day in range(7):
        store.save(built.settings.publication_dir, gh, lambda day=day: NOW + timedelta(days=day))
    assert len(list(gh.release.iterdir())) == store.COMPLETE.keep
    assert "20270103" in store.restore(tmp_path / "copie", gh)


@pytest.mark.parametrize("step", ["api", "view", "download"])
def test_une_panne_n_est_jamais_prise_pour_une_premiere_execution(built, tmp_path, gh, step):
    store.save(built.settings.publication_dir, gh)
    gh.broken = step
    with pytest.raises(store.GhError, match="502"):
        store.restore(tmp_path / "copie", gh)


def test_un_envoi_rate_garde_l_archive_precedente(built, gh):
    store.save(built.settings.publication_dir, gh, lambda: NOW)
    gh.broken = "upload"
    with pytest.raises(store.GhError):
        store.save(built.settings.publication_dir, gh, lambda: NOW + timedelta(days=1))
    assert [path.name for path in gh.release.iterdir()] == ["publication-20261228T120000Z.tar.gz"]


def test_les_exports_autorises_ont_leur_propre_release_et_n_y_laissent_aucun_reste(built, tmp_path, gh):
    folder = built.settings.publication_dir
    for day in range(3):
        store.save(folder, gh, lambda day=day: NOW + timedelta(days=day), store.PUBLIC)
    assert [path.name for path in gh.release.iterdir()] == ["publication-20261230T120000Z.tar.gz"]
    assert {store.PUBLIC.tag, store.COMPLETE.tag} == {"data-public", "data-publication"}
    assert gh.tags == {"data-public"}
    assert "20261230" in store.restore(tmp_path / "copie", gh, store.PUBLIC)
    assert "Licence" in store.PUBLIC.notes
