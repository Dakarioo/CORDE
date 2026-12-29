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
PAGES = WORKFLOWS["web-pages"]
HISTORY = WORKFLOWS["data-history"]
COMPLETE = "steps.rights.outputs.public == 'true'"
AUTHORIZED = "steps.rights.outputs.authorized == 'true'"


def triggers(workflow):
    return workflow[True]  # YAML 1.1 lit la clé `on` comme un booléen


def jobs(names=WORKFLOWS):
    return [(f"{name}.{key}", job) for name in names for key, job in WORKFLOWS[name]["jobs"].items()]


def test_les_quatre_declencheurs_existent():
    assert WORKFLOWS.keys() == CALLERS | {"data-pipeline", "data-history", "data-engine-ci", "web-ci", "web-pages"}
    assert {name for name in CALLERS if "schedule" in triggers(WORKFLOWS[name])} == CALLERS - {"data-manual"}
    assert list(triggers(WORKFLOWS["data-manual"])) == ["workflow_dispatch"]
    assert list(triggers(PIPELINE)) == ["workflow_call"]


def test_les_permissions_sont_en_lecture_seule_par_defaut():
    for name, workflow in WORKFLOWS.items():
        assert workflow["permissions"] == {"contents": "read"}, name
    allowed = {"contents": "write", "pages": "write", "id-token": "write"}
    for name, job in jobs():
        asked = {key: value for key, value in job.get("permissions", {}).items() if value != "read"}
        assert asked.items() <= allowed.items(), name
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


def test_l_historique_attend_l_accord_du_proprietaire_et_porte_le_meme_verrou():
    """La variable CORDE_PAGES vaut demande de mise en ligne. Sans elle, ni requête, ni dépôt, ni site."""
    update, site = HISTORY["jobs"]["update"], HISTORY["jobs"]["site"]
    assert set(triggers(HISTORY)) == {"schedule", "workflow_dispatch"}
    assert update["if"] == "vars.CORDE_PAGES == 'true' && github.ref == 'refs/heads/main'"
    assert update["concurrency"] == {"group": "corde-data", "queue": "max"}
    assert update["permissions"] == {"contents": "write"}
    assert (site["needs"], site["if"]) == ("update", "needs.update.outputs.site == 'true'")
    assert site["uses"] == "./.github/workflows/web-pages.yml"


def test_l_historique_ne_passe_que_par_f1db_et_seulement_s_il_y_a_du_nouveau():
    steps = _steps(HISTORY["jobs"]["update"])
    text = "\n".join(step.get("run", "") for step in steps)
    commands = re.findall(r"corde (\w+(?: --\w+)?)", text)
    assert commands == ["rights", "f1db --due", "f1db", "public"]
    assert re.findall(r"publication_store\.py (\w+.*)", text) == ["restore --public", "save --public"]
    named = {step["id"]: step for step in steps if "id" in step}
    assert named["release"]["if"] == "steps.rights.outputs.history == 'true'"
    assert named["sorted"]["if"] == "steps.release.outputs.due == 'true'"
    assert not [step for step in steps if "actions/cache" in step.get("uses", "")]


def test_les_parametres_transmis_existent():
    accepted = triggers(PIPELINE)["workflow_call"]["inputs"]
    for name in CALLERS:
        for job in WORKFLOWS[name]["jobs"].values():
            assert job.get("with", {}).keys() <= accepted.keys(), name
    offered = triggers(WORKFLOWS["data-manual"])["workflow_dispatch"]["inputs"]
    assert offered.keys() == accepted.keys()


def _steps(job):
    return job.get("steps", [])


def test_la_mise_en_ligne_reste_inactive_sans_variable_de_depot():
    site = PIPELINE["jobs"]["site"]
    assert "vars.CORDE_PAGES == 'true'" in site["if"]
    assert "needs.update.outputs.site == 'true'" in site["if"]
    assert site["uses"] == "./.github/workflows/web-pages.yml"


def test_un_seul_workflow_ecrit_le_site():
    """Un dépôt n'a qu'un site : deux façons de l'écrire finiraient par s'écraser."""
    writers = {name for name, job in jobs() for step in _steps(job) if "deploy-pages" in step.get("uses", "")}
    assert writers == {"web-pages.deploy"}
    assert PAGES["concurrency"] == {"group": "corde-pages", "cancel-in-progress": False}


def test_aucune_donnee_ne_sort_sans_droits_etablis():
    """Le dépôt est public : une Release, une page ou un artefact y sont lisibles par tous."""
    update = PIPELINE["jobs"]["update"]
    steps = update["steps"]
    assert update["outputs"] == {"site": "${{ steps.sorted.outputs.site }}"}
    checked = next(index for index, step in enumerate(steps) if step.get("id") == "rights")
    leaving = {i: step for i, step in enumerate(steps) if "publication_store.py" in step.get("run", "")}
    assert len(leaving) == 3 and min(leaving) > checked
    for step in leaving.values():
        assert (AUTHORIZED if "--public" in step["run"] else COMPLETE) in step["if"], step["name"]
    # Une archive complète ne part jamais avec le droit partiel, et l'ensemble partiel est trié juste avant de partir.
    [sorted_set] = [step for step in leaving.values() if "--public" in step["run"]]
    assert re.findall(r"publication_store\.py (\w+.*)", sorted_set["run"]) == ["restore --public", "save --public"]
    assert sorted_set["run"].index("corde public") < sorted_set["run"].index("save --public")


def test_aucun_artefact_ne_contient_de_donnee_reelle():
    for name, job in jobs():
        for step in _steps(job):
            if "actions/upload-artifact" in step.get("uses", ""):
                paths = step["with"]["path"].split()
                assert not [path for path in paths if re.search(r"publication|bronze|silver|gold", path)], name
                assert name != "data-pipeline.update" or "!data-engine/data/journal/changes-*" in paths
    [sent] = [step for name, job in jobs() for step in _steps(job) if "upload-pages-artifact" in step.get("uses", "")]
    assert sent["with"]["path"] == "web/dist"


def test_le_cache_garde_de_quoi_reprendre():
    """GitHub ne retrouve un cache que si ses dossiers sont les mêmes. Sans Silver, le moteur refuse de publier."""
    caches = [step for _, job in jobs() for step in _steps(job) if "actions/cache" in step.get("uses", "")]
    assert len(caches) == 3
    folders = {"bronze", "silver", "journal", "publication"}
    assert {tuple(step["with"]["path"].split()) for step in caches} == {tuple(caches[0]["with"]["path"].split())}
    assert {path.rsplit("/", 1)[-1] for path in caches[0]["with"]["path"].split()} == folders
    # Le calendrier publié décide du week-end de course : il faut l'avoir repris avant de le lire.
    plan = _steps(WORKFLOWS["data-race-weekend"]["jobs"]["plan"])
    order = [next(i for i, step in enumerate(plan) if text in str(step)) for text in ("actions/cache", "corde due")]
    assert order == sorted(order)


def test_le_site_part_seulement_de_main_apres_tous_les_controles():
    steps = {name: _steps(job) for name, job in PAGES["jobs"].items()}
    assert triggers(PAGES)["push"]["branches"] == ["main"]
    assert PAGES["jobs"]["source"]["if"] == "github.ref == 'refs/heads/main'"
    assert set(PAGES["jobs"]["deploy"]["needs"]) == {"source", "tests", "build"}
    assert PAGES["jobs"]["verify"]["needs"] == ["source", "deploy"]
    assert {name for name, job in PAGES["jobs"].items() if "permissions" in job} == {"deploy"}
    sent = next(i for i, step in enumerate(steps["build"]) if "upload-pages-artifact" in step.get("uses", ""))
    assert any("npm run inspect" in step.get("run", "") for step in steps["build"][:sent])
    # Construire le site ne relance jamais le moteur : ni collecte, ni recalcul.
    assert not [step for job in steps.values() for step in job if "uv run" in step.get("run", "")]


def test_le_site_ne_prend_les_donnees_reelles_que_si_la_variable_le_demande():
    """La variable choisit la règle ; le registre des droits, relu deux fois ensuite, garde le dernier mot."""
    build = _steps(PAGES["jobs"]["build"])
    [choose] = [step for step in _steps(PAGES["jobs"]["source"]) if step.get("id") == "choose"]
    assert choose["env"]["PAGES"] == "${{ vars.CORDE_PAGES }}"
    assert 'if [ "$PAGES" = "true" ]; then data=published; else data=demo; fi' in choose["run"]
    [taken] = [step for step in build if "publication_store.py" in step.get("run", "")]
    assert taken["if"] == "needs.source.outputs.data == 'published'"
    assert taken["run"] == "python3 scripts/publication_store.py restore --public"
    [built] = [step for step in build if "BUILD" in step.get("env", {})]
    assert built["env"]["BUILD"].endswith("== 'published' && 'build:published' || 'build' }}")
    [checked] = [step for step in build if "npm run inspect" in step.get("run", "")]
    assert checked["env"]["RULE"].endswith("== 'published' && '--data published' || '' }}")
    tried = {step["run"]: step.get("if") for step in _steps(PAGES["jobs"]["verify"]) if "npm run e2e" in str(step)}
    assert [condition.split()[-1] for condition in tried.values()] == ["'demo'", "'published'"]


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
        ({"ACTION": "export"}, ["export", "--from-bronze", "--online"]),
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
            for command in re.findall(r"corde ([a-z][a-z0-9]*)", step.get("run", "")):
                assert command in ("due", "freshness", "contracts", "rights", "public", "f1db"), name
    _parser().parse_args(["due"])
    _parser().parse_args(["freshness"])
    _parser().parse_args(["rights"])
    _parser().parse_args(["public"])
    _parser().parse_args(["f1db", "--due"])
    _parser().parse_args(["contracts", "--check"])


# --- Dépôt des exports autorisés, exécuté dans bash ---------------------------------------------------------


@pytest.mark.parametrize(
    ("online", "prepared", "sent"),
    [("", "b", True), ("a", "b", True), ("b", "b", False)],
    ids=["premier", "nouveau", "inchangé"],
)
def test_le_depot_compare_a_ce_qui_est_deja_en_ligne(tmp_path, online, prepared, sent):
    """Le cache peut être en avance sur la Release : on repart toujours de ce qui est réellement déposé."""
    done, commands, output = _deposit(tmp_path, online, f"echo {prepared} > publication/public/current.json")
    assert done.returncode == 0, done.stderr
    assert ("save --public" in commands[-1], "site=true" in output) == (sent, sent)
    assert commands[0].endswith("restore --public")


def test_un_tri_refuse_ne_depose_rien(tmp_path):
    done, commands, output = _deposit(tmp_path, "a", "return 1")
    assert done.returncode == 1
    assert output == "" and not any("save" in command for command in commands)


@pytest.mark.parametrize(("prepared", "sent"), [("b", True), ("a", False)], ids=["nouveau", "inchangé"])
def test_l_historique_ne_depose_que_du_nouveau(tmp_path, prepared, sent):
    public = f"echo {prepared} > publication/public/current.json"
    _, commands, output = _deposit(tmp_path, "a", public, HISTORY, start="a")
    assert commands[:2] == ["corde f1db", "corde public"]
    assert ("save --public" in commands[-1], "site=true" in output) == (sent, sent)


@pytest.mark.parametrize("failing", ["corde f1db", "corde public"])
def test_l_historique_s_arrete_au_premier_refus(tmp_path, failing):
    done, commands, output = _deposit(tmp_path, "a", "return 1", HISTORY, start="a", failing=failing)
    assert done.returncode == 1 and commands[-1] == failing
    assert output == ""


def _deposit(tmp_path, online, public, workflow=PIPELINE, start="cache", failing=""):
    bash = _bash()
    if bash is None:
        pytest.skip("bash introuvable")
    [step] = [step for step in workflow["jobs"]["update"]["steps"] if step.get("id") == "sorted"]
    (tmp_path / "publication" / "public").mkdir(parents=True)
    (tmp_path / "publication" / "public" / "current.json").write_text(f"{start}\n", encoding="utf-8", newline="\n")
    fake = f"""uv() {{ shift 2; echo "$*" >> commands; [ "$*" != "{failing}" ] || return 1
      case "$*" in
        *restore*) mkdir -p publication/public; [ -z "$ONLINE" ] || echo "$ONLINE" > publication/public/current.json ;;
        "corde public") {public} ;;
      esac; }}
"""
    script = tmp_path / "step.sh"
    script.write_text(fake + step["run"], encoding="utf-8", newline="\n")
    (tmp_path / "output").write_text("", encoding="utf-8")
    environment = os.environ | {"GITHUB_OUTPUT": "output", "ONLINE": online}
    done = subprocess.run(
        [bash, "--noprofile", "--norc", "-eo", "pipefail", script.name],
        cwd=tmp_path, env=environment, capture_output=True, text=True, encoding="utf-8", timeout=30,
    )  # fmt: skip
    commands = (tmp_path / "commands").read_text(encoding="utf-8").splitlines()
    return done, commands, (tmp_path / "output").read_text(encoding="utf-8")
