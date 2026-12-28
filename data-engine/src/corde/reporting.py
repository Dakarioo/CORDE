"""Bilan d'exploitation : ce qui a été collecté, l'état des données, celui de la publication.

Écrit après chaque commande qui modifie les données : `data/reports/<exécution>.json`, puis `latest.json` et
`latest.md`. Dans GitHub Actions, le même texte s'affiche dans le résumé de l'exécution.
"""

from __future__ import annotations

import json
import os
import xml.etree.ElementTree as ElementTree
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from corde.config import Settings
from corde.engine import Engine
from corde.ingestion.journal import FAILED
from corde.storage.files import read_json, write_atomic, write_json

COUNTS = ("records_read", "records_written", "records_updated", "records_deleted", "records_rejected")


def _lines(paths: list[Path]) -> list[dict[str, Any]]:
    return [json.loads(line) for path in paths for line in path.read_text(encoding="utf-8").splitlines()]


def describe(engine: Engine, tests: Path | None = None) -> dict[str, Any]:
    """État courant. La partie `run` porte sur l'exécution du moteur fourni, le reste sur les données en place."""
    settings, folder = engine.settings, engine.journal.folder
    events = _lines(sorted(folder.glob("????-??.jsonl")))
    loads = _lines(sorted(folder.glob("loads-*.jsonl")))
    freshness = engine.freshness()
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "run": _run(engine, events),
        "last_runs": [item for item in events if item["event"] == "run"][-10:],
        "sources": _sources(settings, events, loads),
        "freshness": {"is_fresh": freshness.is_fresh, "message": freshness.message},
        "quality": _quality(settings),
        "publication": _publication(engine),
        "tests": _tests(tests),
    }


def _run(engine: Engine, events: list[dict[str, Any]]) -> dict[str, Any]:
    journal = engine.journal
    mine = [item for item in events if item["run_id"] == journal.run_id]
    layers: dict[str, dict[str, int]] = {}
    for layer in ("bronze", "silver"):
        loads = [load for load in journal.loads if load.layer == layer]
        layers[layer] = {name: sum(getattr(load, name) for load in loads) for name in COUNTS}
        layers[layer] |= {f"loads_{status}": count for status, count in Counter(load.status for load in loads).items()}
    stages: dict[str, int] = defaultdict(int)
    for item in mine:
        if item["event"] == "stage":
            stages[item["name"]] += item["elapsed_ms"]
        elif item["event"].startswith("fetched"):
            stages["réseau"] += item["elapsed_ms"]
    return {
        "run_id": journal.run_id,
        "started_at": journal.started_at.isoformat(),
        "elapsed_ms": round((datetime.now(UTC) - journal.started_at).total_seconds() * 1000),
        "events": dict(journal.outcomes),
        "layers": layers,
        "stages_ms": dict(stages),
        "errors": [item["error"] for item in mine if item["event"] in ("failed", "event_failed") and "error" in item],
        "deferred": [item["error"] for item in mine if item["event"] == "deferred"],
    }


def _sources(settings: Settings, events: list[dict[str, Any]], loads: list[dict[str, Any]]) -> dict[str, Any]:
    """Une source est indisponible quand sa dernière requête a échoué."""
    found = {}
    for name in settings.sources:
        calls = [item for item in events if item.get("provider") == name and item["event"] != "cache_hit"]
        requests = [item for item in calls if item["event"] in ("fetched_new", "fetched_unchanged", "failed")]
        answered = [item for item in requests if item["event"] != "failed"]
        failed = [item for item in requests if item["event"] == "failed"]
        ingested = [item for item in loads if item["source"] == name and item["status"] != FAILED]
        found[name] = {
            "is_available": not requests or requests[-1]["event"] != "failed",
            "last_answer_at": answered[-1]["at"] if answered else None,
            "last_ingestion_at": ingested[-1]["finished_at"] if ingested else None,
            "requests": len(requests),
            "retries": sum(item.get("attempts", 1) - 1 for item in answered),
            "retried_for": dict(Counter(cause for item in answered for cause in item.get("retried_for", []))),
            "errors": dict(Counter(f"HTTP {item['status']}" if item["status"] else "réseau" for item in failed)),
        }
    return found


def _quality(settings: Settings) -> dict[str, Any]:
    reports = [read_json(path) for path in sorted(settings.quality_dir.glob("*.json"))]
    return {
        item.get("subject") or item["event_id"]: {
            "counts": item["counts"],
            "completeness_pct": item.get("completeness_pct"),
            "anomalies": [
                {name: result[name] for name in ("status", "id", "description", "failed", "tested", "sample")}
                for result in item["results"]
                if result["status"] in ("fail", "warn", "info")
            ],
        }
        for item in reports
    }


def _publication(engine: Engine) -> dict[str, Any] | None:
    manifest = engine.releases.current()
    if manifest is None:
        return None
    kinds: dict[str, dict[str, int]] = defaultdict(lambda: {"files": 0, "bytes": 0, "gzip_bytes": 0, "largest": 0})
    for entry in manifest.files:
        kind = kinds[entry.kind]
        kind["files"] += 1
        kind["bytes"] += entry.bytes
        kind["gzip_bytes"] += entry.gzip_bytes
        kind["largest"] = max(kind["largest"], entry.gzip_bytes)
    return {
        "publication_id": manifest.publication_id,
        "published_at": manifest.published_at.isoformat(),
        "schema_version": manifest.schema_version,
        "seasons": manifest.seasons,
        "events": len(manifest.partitions),
        "provisional": [item.event_id for item in manifest.partitions if item.status == "provisional"],
        "files": len(manifest.files),
        "bytes": sum(entry.bytes for entry in manifest.files),
        "gzip_bytes": sum(entry.gzip_bytes for entry in manifest.files),
        "kinds": dict(sorted(kinds.items())),
    }


def _tests(path: Path | None) -> dict[str, Any] | None:
    """Résultats au format JUnit, tels que `pytest --junitxml` les écrit."""
    if path is None or not path.exists():
        return None
    suites = ElementTree.parse(path).getroot().iter("testsuite")
    totals: dict[str, float] = defaultdict(float)
    for suite in suites:
        for name in ("tests", "failures", "errors", "skipped", "time"):
            totals[name] += float(suite.get(name, 0))
    return {name: round(value, 1) if name == "time" else int(value) for name, value in totals.items()}


def _number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _table(names: list[str], rows: list[list[Any]]) -> list[str]:
    """Tableau Markdown : première colonne à gauche, les autres à droite."""
    lines = [names, ["---", *["---:"] * (len(names) - 1)], *rows]
    return ["", *(f"| {' | '.join(str(cell) for cell in line)} |" for line in lines), ""]


def render(status: dict[str, Any]) -> str:
    """Résumé lisible, en Markdown."""
    run, publication, tests = status["run"], status["publication"], status["tests"]
    state = "À JOUR" if status["freshness"]["is_fresh"] else "EN RETARD"
    durations = "".join(f", {name} {value / 1000:.1f} s" for name, value in run["stages_ms"].items())
    text = ["# CORDE : état des données", ""]
    text += [f"Établi le {status['generated_at'][:16].replace('T', ' à ')} UTC, exécution `{run['run_id']}`.", ""]
    text += [f"**{state}** : {status['freshness']['message']}", "", "## Exécution"]
    text += _table(
        ["Couche", "Lignes lues", "Ajoutées", "Modifiées", "Retirées", "Rejetées"],
        [[name.capitalize(), *(_number(layer[key]) for key in COUNTS)] for name, layer in run["layers"].items()],
    )
    text += [f"Durée : {run['elapsed_ms'] / 1000:.1f} s{durations}."]
    text += [f"- Erreur : {error}" for error in run["errors"]]
    text += [f"- Reporté : {error}" for error in run["deferred"]]
    text += ["", "## Sources"]
    text += _table(
        ["Source", "État", "Dernière réponse", "Requêtes", "Reprises", "Erreurs"],
        [
            [
                name,
                "disponible" if source["is_available"] else "**indisponible**",
                (source["last_answer_at"] or "jamais")[:16].replace("T", " "),
                source["requests"],
                source["retries"],
                ", ".join(f"{cause} × {count}" for cause, count in source["errors"].items()) or "aucune",
            ]
            for name, source in status["sources"].items()
        ],
    )
    text += ["## Qualité"]
    quality = status["quality"].items()
    text += _table(
        ["Sujet", "Réussis", "Alertes", "Échecs", "Complétude"],
        [
            [
                subject,
                *(report["counts"][name] for name in ("pass", "warn", "fail")),
                "sans objet" if report["completeness_pct"] is None else f"{report['completeness_pct']} %",
            ]
            for subject, report in quality
        ],
    )
    text += [
        f"- {subject} : {item['description']} : {item['failed']} sur {item['tested']} ({item['sample']})"
        for subject, report in quality
        for item in report["anomalies"]
        if item["status"] != "info"
    ]
    text += ["", "## Publication", ""]
    if publication is None:
        text.append("Aucune publication.")
    else:
        text += [
            f"`{publication['publication_id']}`, contrat {publication['schema_version']} : "
            f"{publication['files']} fichiers, {publication['bytes'] / 1000:.0f} ko, "
            f"{publication['gzip_bytes'] / 1000:.0f} ko en gzip, {publication['events']} Grand(s) Prix détaillé(s), "
            f"saisons {', '.join(map(str, publication['seasons'])) or 'sans index'}."
        ]
        text += _table(
            ["Type", "Fichiers", "Total gzip (ko)", "Plus lourd (ko)"],
            [
                [name, kind["files"], f"{kind['gzip_bytes'] / 1000:.1f}", f"{kind['largest'] / 1000:.1f}"]
                for name, kind in publication["kinds"].items()
            ],
        )
    if tests:
        passed = tests["tests"] - tests["failures"] - tests["errors"] - tests["skipped"]
        text += ["", "## Tests", "", f"{passed} réussis sur {tests['tests']} en {tests['time']} s."]
    return "\n".join(text) + "\n"


def write_report(engine: Engine, tests: Path | None = None) -> str:
    status, folder = describe(engine, tests), engine.settings.report_dir
    if not engine.journal.outcomes and (folder / "latest.json").exists():
        status["run"] = read_json(folder / "latest.json")["run"]  # simple consultation : dernière exécution réelle
    text = render(status)
    write_json(folder / f"{status['run']['run_id']}.json", status)
    write_json(folder / "latest.json", status)
    write_atomic(folder / "latest.md", text.encode("utf-8"))
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary).open("a", encoding="utf-8") as handle:
            handle.write(text)
    return text
