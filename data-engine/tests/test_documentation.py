"""La documentation générée doit suivre le code."""

import importlib.util

import pytest
from conftest import ROOT

from corde.config import Settings

_spec = importlib.util.spec_from_file_location("make_data_dictionary", ROOT / "scripts" / "make_data_dictionary.py")
generator = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(generator)


@pytest.mark.parametrize("name", generator.GENERATED)
def test_la_partie_generee_correspond_au_code(name):
    report = (ROOT / "reports" / name).read_text(encoding="utf-8")
    assert generator.GENERATED[name](Settings.load(ROOT)) in report
