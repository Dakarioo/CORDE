"""Démonstration complète sur un vrai Grand Prix, dans un dossier vide : vraies requêtes, vraies données.

    uv run python scripts/demonstrate.py --into <dossier vide> [--race-date 2026-12-06]

Étapes : collecte et publication, seconde exécution, panne des fournisseurs, rejeu à la date de la première collecte.
Rien n'est écrit dans `data/` ni dans `publication/`. Le bilan se trouve dans `<dossier>/demonstration.json`.
Environ 130 requêtes. À ne pas lancer pendant une autre collecte : les quotas sont suivis par dossier de données.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLOSED = "http://127.0.0.1:9"  # port fermé : la connexion est vraiment refusée


def fingerprint(folder: Path) -> str:
    """Empreinte de tous les fichiers d'un dossier, chemins compris."""
    digest = hashlib.sha256()
    for path in sorted(item for item in folder.rglob("*") if item.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode() + path.read_bytes())
    return digest.hexdigest()


class Demonstration:
    def __init__(self, into: Path) -> None:
        self.data, self.publication = into / "data", into / "publication"
        self.environment = os.environ | {
            "CORDE_DATA_DIR": str(self.data),
            "CORDE_PUBLICATION_DIR": str(self.publication),
            "PYTHONUTF8": "1",
        }

    def corde(self, *arguments: str, home: Path = ROOT) -> dict[str, Any]:
        start = time.perf_counter()
        done = subprocess.run(
            [sys.executable, "-m", "corde", *arguments],
            env=self.environment | {"CORDE_HOME": str(home)},
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        seconds = round(time.perf_counter() - start, 1)
        print(f"$ corde {' '.join(arguments)}  -> code {done.returncode}, {seconds} s", flush=True)
        return {
            "command": " ".join(arguments),
            "exit_code": done.returncode,
            "seconds": seconds,
            "output": (done.stdout + done.stderr).strip().splitlines(),
        }

    def state(self) -> dict[str, Any]:
        """Ce que la dernière commande a laissé : comptages du bilan et empreinte de la publication."""
        report = json.loads((self.data / "reports" / "latest.json").read_text(encoding="utf-8"))
        return {
            "layers": report["run"]["layers"],
            "events": report["run"]["events"],
            "stages_ms": report["run"]["stages_ms"],
            "sources": report["sources"],
            "quality": {name: item["counts"] | {"completeness_pct": item["completeness_pct"]}
                        for name, item in report["quality"].items()},
            "publication": report["publication"],
            "publication_fingerprint": fingerprint(self.publication),
        }  # fmt: skip


def outage(into: Path) -> Path:
    """Copie de la configuration où aucun fournisseur ne répond."""
    home = into / "panne"
    shutil.copytree(ROOT / "config", home / "config")
    path = home / "config" / "sources.toml"
    text = re.sub(r'base_url = ".*"', f'base_url = "{CLOSED}"', path.read_text(encoding="utf-8"))
    path.write_text(text, encoding="utf-8")
    return home


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--into", type=Path, required=True)
    parser.add_argument("--race-date", default="2026-12-06")
    arguments = parser.parse_args()
    into = arguments.into.resolve()
    if into.exists() and any(into.iterdir()):
        sys.exit(f"{into} n'est pas vide")
    into.mkdir(parents=True, exist_ok=True)
    demo, race = Demonstration(into), ("--race-date", arguments.race_date)
    steps: dict[str, Any] = {}

    steps["collecte"] = demo.corde("run", *race) | demo.state()
    collected_at = datetime.now(UTC)
    steps["seconde_execution"] = demo.corde("run", *race) | demo.state()
    steps["panne"] = demo.corde("run", *race, "--force", home=outage(into)) | demo.state()
    steps["fraicheur_apres_panne"] = demo.corde("freshness", "--max-lag-h", "100000")
    replayed = into / "rejeu"
    steps["rejeu"] = demo.corde("replay", *race, "--as-of", collected_at.isoformat(), "--into", str(replayed))

    def files(publication: Path) -> dict[str, str]:
        name = json.loads((publication / "current.json").read_text(encoding="utf-8"))["publication_id"]
        manifest = json.loads((publication / "releases" / name / "v1" / "manifest.json").read_text(encoding="utf-8"))
        return {entry["path"]: entry["sha256"] for entry in manifest["files"]}

    first, second, broken = (steps[name] for name in ("collecte", "seconde_execution", "panne"))
    silver, bronze = second["layers"]["silver"], second["layers"]["bronze"]
    verdict = {
        "collecte réussie": first["exit_code"] == 0,
        "seconde exécution sans requête": second["events"].get("fetched_new", 0) == 0
        and second["events"].get("fetched_unchanged", 0) == 0,
        "seconde exécution sans ligne ajoutée": silver["records_written"] == bronze["records_written"] == 0,
        "seconde exécution : publication identique": second["publication_fingerprint"]
        == first["publication_fingerprint"],
        "panne signalée par le code de sortie": broken["exit_code"] == 1,
        "panne : publication intacte": broken["publication_fingerprint"] == first["publication_fingerprint"],
        "publication lisible après la panne": steps["fraicheur_apres_panne"]["exit_code"] == 0,
        "rejeu : mêmes fichiers, octet pour octet": files(replayed / "publication") == files(demo.publication),
    }
    summary = {"race_date": arguments.race_date, "at": collected_at.isoformat(), "verdict": verdict, "steps": steps}
    (into / "demonstration.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, is_met in verdict.items():
        print(f"{'OK   ' if is_met else 'ÉCHEC'} {name}")
    return 0 if all(verdict.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
