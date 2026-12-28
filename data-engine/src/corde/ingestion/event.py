"""Collecte d'un Grand Prix et construction de sa partition Silver."""

from __future__ import annotations

from collections.abc import Collection, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

import polars as pl

from corde import __version__
from corde.config import Settings
from corde.ingestion.collect import Collected, Collector, MissingOffline
from corde.ingestion.journal import LOADED, UNCHANGED, Journal, Load
from corde.storage.lake import Lake
from corde.transformations.identity import IdentityMap, race_start
from corde.transformations.silver import (
    EventBuilder,
    EventRef,
    SessionInputs,
    SessionRef,
    TelemetryWindow,
    build_season,
    frame,
    locate_event,
)

SEASON_RESOURCES = (
    "races",
    "drivers",
    "constructors",
    "driver_standings",
    "constructor_standings",
    "season_results",
    "season_qualifying",
    "season_sprints",
)
# Sans l'une d'elles, une séance n'est pas exploitable.
ESSENTIAL = ("official", "drivers", "laps", "stints")


class UnknownEvent(Exception):
    pass


class NotYetAvailable(Exception):
    """La séance est terminée mais un fournisseur ne l'a pas encore mise en ligne : à reprendre plus tard."""


class SessionMissing(Exception):
    """Même manque, longtemps après la séance : ce n'est plus un retard mais une anomalie à signaler."""


# Séance, code du pilote et numéro du tour dont la télémétrie est demandée.
LapRequest = tuple[str, str, int]


@dataclass(frozen=True)
class _Target:
    session: str
    driver_id: str
    car_number: int
    lap_number: int
    start: datetime
    end: datetime
    is_featured: bool = False
    is_requested: bool = False


@dataclass(frozen=True)
class SeasonData:
    season: int
    raw: dict[str, list[dict[str, Any]]]
    sources: list[Collected]

    def race_on(self, day: date) -> dict[str, Any]:
        for race in self.raw["races"]:
            if race_start(race).date() == day:
                return race
        raise UnknownEvent(f"Aucune course le {day} dans la saison {self.season}")


class EventPipeline:
    def __init__(self, settings: Settings, collector: Collector, journal: Journal) -> None:
        self.settings = settings
        self.collector = collector
        self.journal = journal
        self.lake = Lake(settings.silver_dir)
        self.identity = IdentityMap(settings.identity_overrides)

    def load_season(self, season: int, *, force: bool = False, is_late: bool = False) -> SeasonData:
        """`is_late` : une course vient de finir et ses résultats manquent encore, le cache expire donc plus tôt."""
        cache = self.settings.pipeline["cache"]
        is_over = season < self.collector.now().year
        name = "retry_ttl_h" if is_late else "history_ttl_h" if is_over else "season_ttl_h"
        options = {"ttl": timedelta(hours=cache[name]), "force": force}
        sources = [self.collector.collect("jolpica", name, season=season, **options) for name in SEASON_RESOURCES]
        sources.append(self.collector.collect("openf1", "sessions", year=season, **options))
        raw = {source.resource: source.records for source in sources[:-1]}
        raw["openf1_sessions"] = sources[-1].records
        started = datetime.now(UTC)
        provenance = [{"season": season, **_origin(source)} for source in sources]
        frames = build_season(season, raw, self.identity)
        self._write(frames | {"season_provenance": frame("season_provenance", provenance)}, started, season)
        return SeasonData(season, raw, sources)

    def load_event(
        self,
        data: SeasonData,
        race_date: date,
        codes: list[str],
        compare: list[str] | None = None,
        *,
        is_published: bool = False,
        force: Collection[str] = (),
        laps: Collection[LapRequest] = (),
    ) -> EventRef:
        """`compare` : deux pilotes dont la comparaison sera publiée ; par défaut, la première ligne.

        `laps` : tours à échantillonner en plus des meilleurs tours de qualifications.

        `is_published` : ces séances sont déjà en ligne. Tant qu'elles ne le sont pas, une réponse incomplète ne doit
        pas rester en cache : elle est redemandée bien plus tôt. `force` : séances à redemander sans condition.
        """
        event = locate_event(data.race_on(race_date), data.raw["openf1_sessions"], codes)
        options = {
            code: {"ttl": self._ttl(session, is_published), "force": code in force}
            for code, session in event.sessions.items()
        }
        inputs = {code: self._session_inputs(event, session, options[code]) for code, session in event.sessions.items()}
        if "Q" in inputs and "R" in inputs:
            inputs["Q"][0].race_results.extend(inputs["R"][0].official)
        started = datetime.now(UTC)
        builder = EventBuilder(event, self.identity)
        provenance = [_source(event, source, "season") for source in data.sources]
        for code, session in event.sessions.items():
            received, sources = inputs[code]
            provenance += [_source(event, source, code) for source in sources]
            builder.add_session(session, received)
        for window, sources in self._telemetry(event, builder, compare, laps, options):
            provenance += [_source(event, source, telemetry_scope(window)) for source in sources]
            builder.add_telemetry(window)
        frames = builder.frames() | {"provenance": frame("provenance", provenance)}
        self._write(frames, started, event.season, event.event_id)
        return event

    def _write(self, frames: dict[str, pl.DataFrame], started: datetime, season: int, event: str | None = None) -> None:
        """Écrit chaque table et consigne ce qui a été ajouté, modifié, retiré ou rejeté."""
        partition = event or str(season)
        rejected: dict[str, int] = {}
        if event:
            counts = frames["rejected_record"].group_by("table_name").agg(pl.col("occurrences").sum())
            rejected = dict(counts.iter_rows())
        for table, content in frames.items():
            change = self.lake.write(table, content, season=season, event=event)
            has_changed = bool(change.inserted or change.updated or change.deleted)
            if has_changed and not change.is_first:
                self.journal.change(table, partition, change.cells, change.inserted + change.updated + change.deleted)
            self.journal.load(
                Load(
                    layer="silver",
                    source="bronze",
                    entity=table,
                    scope=partition,
                    started_at=started,
                    status=LOADED if has_changed else UNCHANGED,
                    records_read=change.rows + rejected.get(table, 0),
                    records_written=change.inserted,
                    records_updated=change.updated,
                    records_deleted=change.deleted,
                    records_rejected=rejected.get(table, 0),
                    source_version=__version__,
                )
            )

    def _ttl(self, session: SessionRef, is_published: bool) -> timedelta | None:
        """Les commissaires peuvent corriger un résultat pendant quelques jours ; ensuite il ne bouge plus."""
        cache = self.settings.pipeline["cache"]
        if self._is_final(session):
            return None
        return timedelta(hours=cache["provisional_ttl_h" if is_published else "retry_ttl_h"])

    def _is_final(self, session: SessionRef) -> bool:
        delay = timedelta(days=self.settings.pipeline["cache"]["final_after_days"])
        return self.collector.now() > session.ends_at + delay

    def _session_inputs(
        self, event: EventRef, session: SessionRef, options: dict[str, Any]
    ) -> tuple[SessionInputs, list[Collected]]:
        sources: list[Collected] = []

        def openf1(resource: str) -> list[dict[str, Any]]:
            sources.append(self.collector.collect("openf1", resource, session_key=session.openf1_key, **options))
            return sources[-1].records

        def jolpica(resource: str) -> list[dict[str, Any]]:
            sources.append(
                self.collector.collect("jolpica", resource, season=event.season, round=event.round, **options)
            )
            return sources[-1].records

        race = session.code == "R"
        inputs = SessionInputs(
            official=jolpica("results" if race else "qualifying"),
            drivers=openf1("drivers"),
            laps=openf1("laps"),
            stints=openf1("stints"),
            race_control=openf1("race_control"),
            weather=openf1("weather"),
            openf1_result=openf1("session_result"),
            pit=openf1("pit") if race else [],
            reference_laps=jolpica("laps") if race else [],
            reference_pits=jolpica("pitstops") if race else [],
        )
        if absent := [name for name in ESSENTIAL if not getattr(inputs, name)]:
            problem = SessionMissing if self._is_final(session) else NotYetAvailable
            raise problem(f"{session.session_id} : aucune donnée ({', '.join(absent)})")
        return inputs, sources

    def _telemetry(
        self,
        event: EventRef,
        builder: EventBuilder,
        compare: list[str] | None,
        requested: Collection[LapRequest],
        options: dict[str, dict[str, Any]],
    ) -> Iterator[tuple[TelemetryWindow, list[Collected]]]:
        """Tours échantillonnés, demandés par fenêtre de temps : jamais une séance entière."""
        margin = timedelta(seconds=self.settings.pipeline["telemetry"]["window_margin_s"])
        for target in self._sampled(event, builder, compare, requested):
            session = event.sessions[target.session]
            scope = {
                "session_key": session.openf1_key, "driver_number": target.car_number,
                "since": target.start - margin, "until": target.end + margin,
            }  # fmt: skip
            try:
                car = self.collector.collect("openf1", "car_data", **options[target.session], **scope)
                location = self.collector.collect("openf1", "location", **options[target.session], **scope)
            except MissingOffline:
                # Rejeu hors ligne d'une collecte qui couvrait moins de pilotes : on reconstruit avec ce qui existe.
                self.journal.write("telemetry_skipped", session_id=session.session_id, driver=target.driver_id)
                continue
            window = TelemetryWindow(
                session.session_id,
                target.driver_id,
                target.lap_number,
                car.records,
                location.records,
                is_featured=target.is_featured,
                is_requested=target.is_requested,
            )
            yield window, [car, location]

    def _sampled(
        self, event: EventRef, builder: EventBuilder, compare: list[str] | None, requested: Collection[LapRequest]
    ) -> list[_Target]:
        """Meilleur tour valide de qualifications des premiers classés, puis tours demandés, maintenant ou avant."""
        laps = {
            (row["session_id"], row["driver_id"], row["lap_number"]): row
            for row in sorted(builder.rows["lap"], key=lambda row: (row["lap_time_ms"] or 0, row["lap_number"]))
            if row["lap_time_ms"] is not None and row["started_at"] is not None
        }
        entries = {(row["session_id"], row["code"]): row for row in builder.rows["entry"]}

        def target(session: str, entry: dict[str, Any], lap: dict[str, Any], **flags: bool) -> _Target:
            end = lap["started_at"] + timedelta(milliseconds=lap["lap_time_ms"])
            return _Target(
                session, entry["driver_id"], entry["car_number"], lap["lap_number"], lap["started_at"], end, **flags
            )

        found: dict[tuple[str, str, int], _Target] = {}
        if qualifying := event.sessions.get("Q"):
            session_id = qualifying.session_id
            present = {code: row for (session, code), row in entries.items() if session == session_id}
            ranks = {row["driver_id"]: row["position"] for row in builder.rows["qualifying_result"]}
            ranked = sorted(present, key=lambda code: ranks.get(present[code]["driver_id"], len(present)))
            compare = compare or ranked[:2]
            for code in compare:
                if code not in present:
                    raise UnknownEvent(f"{code} n'a pas participé à {session_id}")
            for code in dict.fromkeys([*compare, *ranked[: self.settings.pipeline["telemetry"]["drivers"]]]):
                entry = present[code]
                valid = [lap for key, lap in laps.items() if key[:2] == (session_id, entry["driver_id"])]
                best = next((lap for lap in valid if not lap["is_deleted"]), None)
                if best:
                    key = (session_id, entry["driver_id"], best["lap_number"])
                    found[key] = target("Q", entry, best, is_featured=code in compare)
        wanted = [
            (f"{event.event_id}_{session}", entries[f"{event.event_id}_{session}", code]["driver_id"], number)
            if (f"{event.event_id}_{session}", code) in entries
            else (f"{event.event_id}_{session}", code, number)
            for session, code, number in requested
        ]
        cars = {(row["session_id"], row["driver_id"]): row for row in builder.rows["entry"]}
        for key in dict.fromkeys(wanted):
            if key not in laps:
                raise UnknownEvent(f"{key[0]} : tour {key[2]} de {key[1]} absent ou non chronométré")
        # Un tour demandé autrefois peut avoir disparu d'une séance corrigée : il n'est alors plus conservé.
        kept = [key for key in self._requested_before(event) if key in laps]
        for key in dict.fromkeys([*wanted, *kept]):
            if key not in found:
                found[key] = target(key[0].rsplit("_", 1)[1], cars[key[:2]], laps[key], is_requested=True)
        return list(found.values())

    def _requested_before(self, event: EventRef) -> list[tuple[str, str, int]]:
        known = self.lake.read("telemetry_lap", season=event.season, event=event.event_id)
        if "is_requested" not in known.columns:  # partition écrite avant l'ajout de la colonne
            return []
        return known.filter(pl.col("is_requested")).select("session_id", "driver_id", "lap_number").rows()


def telemetry_scope(window: TelemetryWindow) -> str:
    """Portée de collecte d'un tour : `Q:pilote`, ou `R:pilote:tour` pour un tour demandé."""
    scope = f"{window.session_id.rsplit('_', 1)[1]}:{window.driver_id}"
    return f"{scope}:{window.lap_number}" if window.is_requested else scope


def _source(event: EventRef, source: Collected, scope: str) -> dict[str, Any]:
    return {"event_id": event.event_id, "scope": scope, **_origin(source)}


def _origin(source: Collected) -> dict[str, Any]:
    return {
        "provider": source.provider,
        "resource": source.resource,
        "record_count": len(source.records),
        "collected_at": source.collected_at,
        "checked_at": source.checked_at,
    }
