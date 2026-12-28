"""Décide quoi collecter. Fonctions pures : l'horloge et l'état publié sont des paramètres."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from corde.models.publication import Manifest, Partition, QualifyingFile, RaceFile
from corde.transformations.identity import event_id, qualifying_start, race_start

RACE_DURATION = timedelta(hours=2)  # durée maximale réglementaire hors interruption
QUALIFYING_DURATION = timedelta(hours=1)

MISSING = "missing"  # Grand Prix jamais publié
NEW_SESSION = "new_session"  # une séance s'est ajoutée depuis la publication
CORRECTED = "corrected"  # le fournisseur a changé un résultat déjà publié
PROVISIONAL = "provisional"  # résultat encore susceptible d'être corrigé
FORCED = "forced"  # demandé explicitement


@dataclass(frozen=True)
class Scheduled:
    """Un Grand Prix au calendrier et la fin prévue de ses séances suivies."""

    event_id: str
    start: datetime
    ends: dict[str, datetime]

    @classmethod
    def planned(cls, identifier: str, start: datetime, qualifying: datetime | None) -> Scheduled:
        # Sans horaire de qualifications, on attend la fin de la course pour tout prendre ensemble.
        race_end = start + RACE_DURATION
        qualifying_end = qualifying + QUALIFYING_DURATION if qualifying else race_end
        return cls(identifier, start, {"Q": qualifying_end, "R": race_end})

    def finished(self, now: datetime, settle: timedelta) -> list[str]:
        return [code for code, end in self.ends.items() if now >= end + settle]


def read_calendar(races: list[dict[str, Any]]) -> list[Scheduled]:
    return [Scheduled.planned(event_id(race_start(race)), race_start(race), qualifying_start(race)) for race in races]


@dataclass(frozen=True)
class Due:
    event_id: str
    race_date: date
    reason: str
    sessions: list[str] = field(default_factory=lambda: ["Q", "R"])


def plan_refresh(
    calendar: list[Scheduled],
    partitions: list[Partition],
    now: datetime,
    settings: dict[str, Any],
    *,
    backfill: bool = False,
    corrected: frozenset[str] = frozenset(),
) -> list[Due]:
    """Du plus récent au plus ancien. Un Grand Prix définitif n'est redemandé que si un résultat a changé."""
    known = {item.event_id: item for item in partitions}
    settle = timedelta(hours=settings["refresh"]["settle_h"])
    window = timedelta(days=settings["refresh"]["window_days"])
    recheck = timedelta(hours=settings["cache"]["provisional_ttl_h"])
    due = []
    for item in sorted(calendar, key=lambda item: item.start, reverse=True):
        finished = item.finished(now, settle)
        if not finished:
            continue
        partition = known.get(item.event_id)
        reason = None
        if partition is None:
            if backfill or now - max(item.ends[code] for code in finished) <= window:
                reason = MISSING
        elif set(finished) - set(partition.sessions):
            reason = NEW_SESSION
        elif item.event_id in corrected:
            reason = CORRECTED
        elif partition.status == "provisional" and now - partition.checked_at >= recheck:
            reason = PROVISIONAL
        if reason:
            due.append(Due(item.event_id, item.start.date(), reason, finished))
    return due


def result_differences(published: list[RaceFile | QualifyingFile], season: dict[str, dict[str, Any]]) -> list[str]:
    """Résultats publiés qui ne sont plus ceux du fournisseur.

    `season` : résultats de la saison pour ce Grand Prix, par `<séance>|<pilote>`. Une seule lecture de la saison
    suffit ainsi à surveiller toutes ses courses.
    """
    differences = []
    for file in published:
        for row in file.results:
            current = season.get(f"{file.session}|{row.driver_id}")
            if current is None:
                differences.append(f"{file.session} {row.driver_id} : absent des résultats de la saison")
                continue
            ours = _race_values(row) if isinstance(file, RaceFile) else _qualifying_values(row)
            differences += [
                f"{file.session} {row.driver_id} {name} : {value} publié, {current[name]} chez le fournisseur"
                for name, value in ours.items()
                if value != current[name]
            ]
    return differences


def _race_values(row: Any) -> dict[str, Any]:
    names = ("constructor_id", "position", "grid", "laps", "status", "points", "total_time_ms")
    return {"position_text": row.finish} | {name: getattr(row, name) for name in names}


def _qualifying_values(row: Any) -> dict[str, Any]:
    q1, q2, q3 = row.phases_ms
    return {"position": row.position, "q1_ms": q1, "q2_ms": q2, "q3_ms": q3}


@dataclass(frozen=True)
class Freshness:
    is_fresh: bool
    message: str


def assess_freshness(
    manifest: Manifest | None, calendar: list[tuple[str, str, datetime]], now: datetime, max_lag: timedelta
) -> Freshness:
    """La dernière course terminée depuis plus de `max_lag` est-elle en ligne ?

    `calendar` contient l'identifiant, le nom et le départ de chaque course.
    """
    if manifest is None:
        return Freshness(False, "Aucune publication")
    finished = [race for race in calendar if now - (race[2] + RACE_DURATION) > max_lag]
    if not finished:
        return Freshness(True, "Aucune course terminée au calendrier")
    published = {item.event_id: item for item in manifest.partitions}
    latest, name, start = max(finished, key=lambda race: race[2])
    same_season = [race[0] for race in finished if race[2].year == start.year]
    covered = sum(race in published for race in same_season)
    coverage = f"{covered} Grand(s) Prix en ligne sur {len(same_season)} courus en {start.year}"
    partition = published.get(latest)
    if partition is None or "R" not in partition.sessions:
        late = now - (start + RACE_DURATION)
        return Freshness(False, f"{name} manque depuis {late.total_seconds() / 3600:.0f} h ; {coverage}")
    return Freshness(
        True,
        f"{name} en ligne ({partition.status}), données du {partition.data_updated_at:%d/%m/%Y %H:%M} UTC, "
        f"contrôle le plus ancien le {partition.checked_at:%d/%m/%Y %H:%M} UTC ; {coverage}",
    )
