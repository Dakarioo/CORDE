"""Évolution du modèle Silver : que deviennent les partitions déjà écrites ?"""

import polars as pl
import pytest
from conftest import EVENT

from corde.storage.lake import Lake, SchemaMismatch


def _drop(workshop, column):
    """Partition de tours telle qu'une version précédente du modèle l'aurait écrite."""
    path = Lake(workshop.settings.silver_dir)._path("lap", 2026, EVENT)
    pl.read_parquet(path).drop(column).write_parquet(path)


def test_une_colonne_facultative_ajoutee_au_modele_se_lit_vide(workshop):
    lake = Lake(workshop.settings.silver_dir)
    recent = lake.read("lap", season=2026, event=EVENT).with_columns(
        pl.col("session_id").str.replace(EVENT, "evt_20261129")
    )
    lake.write("lap", recent, season=2026, event="evt_20261129")
    _drop(workshop, "correction")
    workshop.engine().build()
    assert workshop.engine().check(EVENT).blocking == []


def test_une_colonne_obligatoire_ajoutee_impose_de_reconstruire(workshop):
    _drop(workshop, "is_deleted")
    with pytest.raises(SchemaMismatch, match=f"{EVENT}.*is_deleted.*--from-bronze"):
        workshop.engine().build()


def test_une_table_mal_typee_n_est_jamais_ecrite(tmp_path):
    with pytest.raises(SchemaMismatch):
        Lake(tmp_path).write("weather", pl.DataFrame({"session_id": ["x"]}), season=2026, event=EVENT)


# --- Différences entre deux versions d'une partition ------------------------------------------------------


@pytest.fixture
def stints(built):
    return Lake(built.settings.silver_dir).read("stint", season=2026, event=EVENT)


def test_une_partition_identique_n_est_pas_reecrite(tmp_path, stints):
    lake = Lake(tmp_path)
    first = lake.write("stint", stints, season=2026, event=EVENT)
    assert (first.is_first, first.inserted, first.updated, first.deleted) == (True, stints.height, 0, 0)
    [path] = tmp_path.rglob("*.parquet")
    before = path.stat().st_mtime_ns
    again = lake.write("stint", stints.sample(fraction=1, shuffle=True, seed=1), season=2026, event=EVENT)
    assert (again.inserted, again.updated, again.deleted) == (0, 0, 0)
    assert path.stat().st_mtime_ns == before


def test_les_lignes_ajoutees_modifiees_et_retirees_sont_comptees(tmp_path, stints):
    lake = Lake(tmp_path)
    lake.write("stint", stints[1:], season=2026, event=EVENT)
    changed = stints[:-1].with_columns(
        pl.when(pl.int_range(pl.len()) == 2).then(pl.lit("WET")).otherwise("compound").alias("compound")
    )
    change = lake.write("stint", changed, season=2026, event=EVENT)
    assert (change.inserted, change.updated, change.deleted) == (1, 1, 1)
    [cell] = change.cells
    assert (cell["column"], cell["before"], cell["after"]) == ("compound", stints["compound"][2], "WET")


def test_une_nouvelle_date_de_controle_n_est_pas_une_modification(tmp_path, built):
    lake = Lake(tmp_path)
    frame = Lake(built.settings.silver_dir).read("provenance", season=2026, event=EVENT)
    lake.write("provenance", frame, season=2026, event=EVENT)
    later = frame.with_columns(pl.col("checked_at").dt.offset_by("1d"))
    change = lake.write("provenance", later, season=2026, event=EVENT)
    assert (change.updated, change.cells) == (0, [])
    assert lake.read("provenance", season=2026, event=EVENT)["checked_at"].equals(later["checked_at"])
