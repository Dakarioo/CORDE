"""Workflows GitHub Actions : permissions, verrou, versions figées, et commandes réellement acceptées par la CLI.

Ils ne sont pas exécutés ici par GitHub : seul leur contenu est vérifié, et l'étape principale est lancée dans bash
avec un faux `uv`.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from conftest import ROOT

from corde.cli import _parser

FOLDER = ROOT.parent / ".github" / "workflows"
WORKFLOWS = {path.stem: yaml.safe_load(path.read_text(encoding="utf-8")) for path in FOLDER.glob("*.yml")}
CALLERS = {"data-daily", "data-race-weekend", "data-maintenance", "data-manual"}
PIPELINE = WORKFLOWS["data-pipeline"]
RIGHTS = "steps.rights.outputs.public == 'true'"


def triggers(workflow):
    return workflow[True]  # YAML 1.1 lit la clé `on` comme un booléen


def jobs(names=WORKFLOWS):
    return [(f"{name}.{key}", job) for name in names for key, job in WORKFLOWS[name]["jobs"].items()]


def test_les_quatre_declencheurs_existent():
    assert WORKFLOWS.keys() == CALLERS | {"data-pipeline", "data-engine-ci", "web-ci", "web-pages"}
    assert {name for name in CALLERS if "schedule" in triggers(WORKFLOWS[name])} == CALLERS - {"data-manual"}
    assert list(triggers(WORKFLOWS["data-manual"])) == ["workflow_dispatch"]
    assert list(triggers(PIPELINE)) == ["workflow_call"]


def test_les_permissions_sont_en_lecture_seule_par_defaut():
    for name, workflow in WORKFLOWS.items():
        assert workflow["permissions"] == {"contents": "read"}, name
    allowed = {"contents": "write", "pages": "write", "id-token": "write"}
    for name, job in jobs():
        assert job.get("permissions", {}).items() <= allowed.items(), name
        assert "secrets" not in job, name


def test_aucun_secret_n_est_utilise():
    for path in FOLDER.glob("*.yml"):
        assert "secrets." not in path.read_text(encoding="utf-8"), path.name


def test_chaque_action_externe_est_figee_par_son_empreinte():
    for name, job in jobs():
        for step in job.get("steps", []):
            if uses := step.get("uses"):
                assert re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", uses), f"{name} : {uses}"


def test_chaque_travail_a_une_duree_limite():
    for name, job in jobs():
        assert "uses" in job or job["timeout-minutes"] <= 45, name


def test_toute_ecriture_passe_par_le_meme_verrou_sans_annulation():
    writing = {name: job for name, job in jobs(CALLERS) if "uses" in job}
    assert len(writing) == len(CALLERS)
    for name, job in writing.items():
        assert job["uses"] == "./.github/workflows/data-pipeline.yml"
        assert job["concurrency"] == {"group": "corde-data", "queue": "max"}, name
    # Un verrou identique dans le pipeline appelé bloquerait l'appelant contre lui-même.
    assert "concurrency" not in PIPELINE
    assert all("concurrency" not in job for job in PIPELINE["jobs"].values())


def test_les_parametres_transmis_existent():
    accepted = triggers(PIPELINE)["workflow_call"]["inputs"]
    for name in CALLERS:
        for job in WORKFLOWS[name]["jobs"].values():
            assert job.get("with", {}).keys() <= accepted.keys(), name
    offered = triggers(WORKFLOWS["data-manual"])["workflow_dispatch"]["inputs"]
    assert offered.keys() == accepted.keys()


def test_la_mise_en_ligne_reste_inactive_sans_variable_de_depot():
    assert "vars.CORDE_PAGES == 'true'" in PIPELINE["jobs"]["deploy"]["if"]
    for step in PIPELINE["jobs"]["update"]["steps"]:
        if "site" in str(step):
            assert step["if"] == f"vars.CORDE_PAGES == 'true' && {RIGHTS}"


def test_aucune_donnee_ne_sort_sans_droits_etablis():
    """Le dépôt est public : une Release, une page ou un artefact y sont lisibles par tous."""
    update = PIPELINE["jobs"]["update"]
    steps = update["steps"]
    assert update["outputs"]["public"] == "${{ steps.rights.outputs.public }}"
    assert "needs.update.outputs.public == 'true'" in PIPELINE["jobs"]["deploy"]["if"]
    checked = next(index for index, step in enumerate(steps) if step.get("id") == "rights")
    leaving = [index for index, step in enumerate(steps) if "gh release" in step.get("run", "") or "pages" in str(step)]
    assert leaving and min(leaving) > checked
    for index in leaving:
        assert RIGHTS in steps[index]["if"], steps[index]["name"]
    for step in steps:
        if "upload-artifact" in step.get("uses", ""):
            paths = step["with"]["path"].split()
            assert not [path for path in paths if re.search(r"publication|bronze|silver|gold", path)], step["name"]
            assert "!data-engine/data/journal/changes-*" in paths


def test_la_demonstration_part_seulement_de_main_apres_tous_les_controles():
    """Elle ne touche jamais au moteur, et s'efface si la publication de données réelles est un jour activée."""
    workflow = WORKFLOWS["web-pages"]
    steps = {name: job.get("steps", []) for name, job in workflow["jobs"].items()}
    assert triggers(workflow)["push"]["branches"] == ["main"]
    assert workflow["jobs"]["source"]["if"] == "github.ref == 'refs/heads/main' && vars.CORDE_PAGES != 'true'"
    assert workflow["concurrency"] == {"group": "corde-pages", "cancel-in-progress": False}
    assert set(workflow["jobs"]["deploy"]["needs"]) == {"source", "tests", "build"}
    assert workflow["jobs"]["verify"]["needs"] == ["source", "deploy"]
    assert {name for name, job in workflow["jobs"].items() if "permissions" in job} == {"deploy"}
    sent = next(i for i, step in enumerate(steps["build"]) if "upload-pages-artifact" in step.get("uses", ""))
    assert any("npm run inspect" in step.get("run", "") for step in steps["build"][:sent])
    assert not [step for job in steps.values() for step in job if "uv run" in step.get("run", "")]
    assert "web-pages" not in str([WORKFLOWS[name] for name in CALLERS | {"data-pipeline"}])


def test_les_declenchements_programmes_restent_inactifs_sans_variable_de_depot():
    """Envoyer le code sur GitHub ne doit pas lancer de collecte ni publier de données."""
    for name in CALLERS - {"data-manual"}:
        for key, job in WORKFLOWS[name]["jobs"].items():
            assert job.get("needs") or job["if"] == "vars.CORDE_SCHEDULE == 'true'", f"{name}.{key}"


def test_aucune_expression_n_est_injectee_dans_un_script():
    """Une valeur saisie à la main ne doit jamais devenir du code : elle passe par une variable d'environnement."""
    for name, job in jobs():
        for step in job.get("steps", []):
            assert "${{" not in step.get("run", ""), name


def test_les_dossiers_et_scripts_cites_existent():
    text = "\n".join(path.read_text(encoding="utf-8") for path in FOLDER.glob("*.yml"))
    for script in set(re.findall(r"scripts/\w+\.py", text)):
        assert (ROOT / script).exists()


# --- Étape principale, exécutée dans bash -----------------------------------------------------------------


def _bash():
    """Bash de Git sous Windows : celui de System32 lance WSL."""
    if os.name != "nt":
        return shutil.which("bash")
    folders = Path(shutil.which("git") or "").parents
    return next((str(path) for folder in folders if (path := folder / "bin" / "bash.exe").exists()), None)


@pytest.fixture
def execute(tmp_path):
    bash = _bash()
    if bash is None:
        pytest.skip("bash introuvable")
    [step] = [step for step in PIPELINE["jobs"]["update"]["steps"] if step.get("id") == "execute"]
    script, output = tmp_path / "step.sh", tmp_path / "output"
    recorded = "printf '%s\\n' \"$@\" > arguments"
    fake = f'uv() {{ shift 3; {recorded}; echo "$NEW" > publication/current.json; return "$CODE"; }}\n'
    script.write_text(fake + step["run"], encoding="utf-8", newline="\n")

    def run(code=0, new="b", **inputs):
        (tmp_path / "publication").mkdir(exist_ok=True)
        (tmp_path / "publication" / "current.json").write_text("a\n", encoding="utf-8", newline="\n")
        output.write_text("", encoding="utf-8")
        values = dict.fromkeys(step["env"], "") | {"BACKFILL": "false", "FORCE": "false", "SESSIONS": "Q,R"} | inputs
        environment = os.environ | values | {"GITHUB_OUTPUT": output.name, "NEW": new, "CODE": str(code)}
        done = subprocess.run(
            [bash, "--noprofile", "--norc", "-eo", "pipefail", script.name],
            cwd=tmp_path, env=environment, capture_output=True, text=True, encoding="utf-8", timeout=30,
        )  # fmt: skip
        sent = tmp_path / "arguments"
        arguments = sent.read_text(encoding="utf-8").splitlines() if sent.exists() else []
        return done.returncode, arguments, "changed=true" in output.read_text(encoding="utf-8")

    return run


@pytest.mark.parametrize(
    ("inputs", "expected"),
    [
        ({"ACTION": "refresh"}, ["refresh"]),
        (
            {"ACTION": "refresh", "SEASON": "2025", "BACKFILL": "true", "MAX_EVENTS": "3"},
            ["refresh", "--season", "2025", "--backfill", "--max-events", "3"],
        ),
        (
            {"ACTION": "run", "RACE_DATE": "2026-12-06", "SESSIONS": "R", "FORCE": "true"},
            ["run", "--race-date", "2026-12-06", "--sessions", "R", "--force"],
        ),
        ({"ACTION": "maintain"}, ["maintain"]),
        ({"ACTION": "export"}, ["export", "--from-bronze"]),
        (
            {"ACTION": "rollback", "PUBLICATION_ID": "20261228T110948Z-4302a3d4"},
            ["rollback", "20261228T110948Z-4302a3d4"],
        ),
    ],
)
def test_chaque_action_donne_une_commande_que_la_cli_accepte(execute, inputs, expected):
    code, arguments, changed = execute(**inputs)
    assert (code, arguments, changed) == (0, expected, True)
    assert _parser().parse_args(arguments).command == expected[0]


def test_une_saisie_malveillante_reste_un_simple_argument(execute, tmp_path):
    code, arguments, _ = execute(ACTION="refresh", SEASON="2026; touch pirate $(touch pirate)")
    assert (code, arguments) == (0, ["refresh", "--season", "2026; touch pirate $(touch pirate)"])
    assert not (tmp_path / "pirate").exists()


def test_un_echec_partiel_conserve_ce_qui_a_ete_publie(execute):
    assert execute(ACTION="refresh", code=1)[0::2] == (1, True)
    assert execute(ACTION="refresh", code=1, new="a")[0::2] == (1, False)


def test_une_action_inconnue_est_refusee(execute):
    assert execute(ACTION="detruire")[:2] == (1, [])


def test_les_autres_commandes_des_workflows_existent():
    for name, job in jobs():
        for step in job.get("steps", []):
            for command in re.findall(r"corde ([a-z]+)", step.get("run", "")):
                assert command in ("due", "freshness", "contracts", "rights"), name
    _parser().parse_args(["due"])
    _parser().parse_args(["freshness"])
    _parser().parse_args(["rights"])
    _parser().parse_args(["contracts", "--check"])
