"""Couverture de l'historique : ce qui est chargé, ce qui manque et ce que coûterait le reste."""

from __future__ import annotations

import json
from collections.abc import Collection
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

import polars as pl

from corde.config import Settings
from corde.ingestion.event import SEASON_RESOURCES
from corde.ingestion.refresh import RACE_DURATION
from corde.storage.lake import Lake

BY_SEASON = {*SEASON_RESOURCES, "sessions"}


def describe_coverage(settings: Settings, published: Collection[str], now: datetime) -> dict[str, Any]:
    lake = Lake(settings.silver_dir)
    settle = timedelta(hours=settings.pipeline["refresh"]["settle_h"])
    seasons = []
    for path in lake.files("event"):
        season = int(path.parent.name.removeprefix("season="))
        events = pl.read_parquet(path).sort("race_start_utc")
        finished = events.filter(pl.col("race_start_utc") <= now - settle - RACE_DURATION)["event_id"].to_list()
        # Un rapprochement avec OpenF1 prouve que la séance existe chez ce fournisseur, sans rien télécharger.
        links = lake.read("xref", season=season).filter(
            (pl.col("entity") == "event") & (pl.col("provider") == "openf1")
        )
        available = [event for event in finished if event in set(links["internal_id"])]
        loaded = {event: _loaded(lake, season, event) for event in finished}
        detailed = [event for event, sessions in loaded.items() if sessions]
        quality = [_completeness(settings.quality_dir / f"{event}.json") for event in detailed]
        seasons.append(
            {
                "season": season,
                "races_planned": events.height,
                "races_finished": len(finished),
                "sessions_available": 2 * len(available),
                "sessions_loaded": sum(map(len, loaded.values())),
                "events_published": sum(event in published for event in finished),
                "laps": _rows(lake, "lap", season),
                # Un tour demandé sans mesure reçue ne compte pas.
                "telemetry_laps": _rows(lake, "telemetry_car", season, "session_id", "driver_id", "lap_number"),
                "telemetry_samples": _rows(lake, "telemetry_car", season),
                "median_completeness_pct": median(known) if (known := [value for value in quality if value]) else None,
                "missing": [event for event in available if not loaded[event]],
                "unavailable": [event for event in finished if event not in available],
            }
        )
    cost = _cost(settings.bronze_dir, len(lake.files("session")))
    missing = sum(len(season["missing"]) for season in seasons)
    hourly = min(count * 3600 / period for count, period in settings.sources["jolpica"].rate_limits)
    remaining = {
        "events": missing,
        "requests": round(missing * cost["requests_per_event"]),
        "megabytes": round(missing * cost["bronze_kilobytes_per_event"] / 1000, 1),
        # Le quota horaire de Jolpica est la contrainte la plus forte d'une longue reprise.
        "minimum_hours": round(missing * cost["jolpica_requests_per_event"] / hourly, 1),
    }
    return {"generated_at": now.isoformat(), "seasons": seasons, "measured_cost": cost, "remaining": remaining}


def _loaded(lake: Lake, season: int, event: str) -> list[str]:
    return sorted(lake.read("session", season=season, event=event)["code"].to_list())


def _rows(lake: Lake, table: str, season: int, *distinct: str) -> int:
    """Lignes d'une table pour la saison, ou nombre de clés `distinct`. Un fichier par Grand Prix, sans clé commune."""
    files = (lake.root / table / f"season={season}").rglob("data.parquet")
    count = pl.struct(distinct).n_unique() if distinct else pl.len()
    return sum(pl.scan_parquet(path).select(count).collect().item() for path in files)


def _completeness(path: Path) -> float | None:
    return json.loads(path.read_text(encoding="utf-8"))["completeness_pct"] if path.exists() else None


def _cost(bronze: Path, events: int) -> dict[str, float]:
    """Coût moyen d'un Grand Prix, mesuré sur les réponses déjà conservées. Une réponse par dossier de requête."""
    requests = {"jolpica": 0, "openf1": 0}
    size = 0
    for provider in requests:
        for folder in (bronze / provider).glob("*/*"):
            if folder.parent.name not in BY_SEASON:
                requests[provider] += 1
                size += sum(path.stat().st_size for path in folder.glob("*.gz"))
    share = max(events, 1)
    return {
        "requests_per_event": round(sum(requests.values()) / share, 1),
        "jolpica_requests_per_event": round(requests["jolpica"] / share, 1),
        "bronze_kilobytes_per_event": round(size / 1000 / share, 1),
    }
