"""Enchaînement complet : collecte, Silver, Gold, contrôles, publication."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import polars as pl

from corde.analytics.gold import build_gold, connect
from corde.config import Settings
from corde.connectors.http import AccessRestricted
from corde.ingestion.collect import Collector, MissingOffline
from corde.ingestion.coverage import describe_coverage
from corde.ingestion.event import EventPipeline, LapRequest, NotYetAvailable, SeasonData
from corde.ingestion.journal import Journal
from corde.ingestion.refresh import (
    CORRECTED,
    Due,
    Freshness,
    Scheduled,
    assess_freshness,
    plan_refresh,
    read_calendar,
    result_differences,
)
from corde.models.publication import EventFile, Partition, QualifyingFile, RaceFile, SeasonFile, TelemetryFile
from corde.quality.checks import QualityReport, run_checks, run_season_checks
from corde.storage.files import write_json
from corde.web_exports.catalog import CatalogExporter
from corde.web_exports.event import EventExporter
from corde.web_exports.public import prepare_public
from corde.web_exports.release import PublicationRejected, PublicationResult, ReleaseStore

RESULT_TABLES = {"R": "season_result", "Q": "season_qualifying"}


class QualityBlocked(PublicationRejected):
    def __init__(self, report: QualityReport) -> None:
        details = "; ".join(f"{item.id} ({item.failed}/{item.tested}, ex. {item.sample})" for item in report.blocking)
        super().__init__(f"{report.subject} : contrôles en échec : {details}")
        self.report = report


@dataclass
class Refreshed:
    """Bilan d'une actualisation. Un report n'est pas un échec : la donnée n'existe pas encore."""

    results: list[PublicationResult] = field(default_factory=list)
    deferred: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)


class Engine:
    def __init__(self, settings: Settings, **collector_options: Any) -> None:
        self.settings = settings
        self.journal = Journal(settings.journal_dir)
        self.collector = Collector.from_settings(settings, self.journal, **collector_options)
        self.pipeline = EventPipeline(settings, self.collector, self.journal)
        self.releases = ReleaseStore(settings)

    # Collecte

    def load_history(self, before: int) -> None:
        """Résultats et classements des saisons précédentes. Le détail des courses se demande une par une."""
        for season in range(self.settings.pipeline["history"]["first_season"], before):
            try:
                self.pipeline.load_season(season)
            except MissingOffline:
                if not self.collector.is_replay:
                    raise
                self.journal.write("history_unknown", season=season)  # pas encore collectée à la date rejouée

    def ingest(
        self,
        race_date: date,
        sessions: list[str],
        compare: list[str] | None = None,
        *,
        force: Collection[str] = (),
        laps: Collection[LapRequest] = (),
    ) -> str:
        """Une séance déjà en ligne est conservée même si elle n'est pas demandée."""
        self.load_history(race_date.year)
        data = self.pipeline.load_season(race_date.year, force=bool(force))
        online = self._partitions().get(f"evt_{race_date:%Y%m%d}")
        codes = sorted({*sessions, *(online.sessions if online else [])})
        compare = compare or self._featured(online)
        event = self.pipeline.load_event(
            data, race_date, codes, compare, is_published=bool(online), force=force, laps=laps
        )
        return event.event_id

    def plan(self, season: int, *, backfill: bool = False) -> tuple[SeasonData, list[Due]]:
        self.load_history(season)
        data = self.pipeline.load_season(season)
        calendar = read_calendar(data.raw["races"])
        if self._is_late(calendar, data):
            data = self.pipeline.load_season(season, is_late=True)
        return data, self._due(calendar, backfill=backfill, corrected=self.corrections(season))

    def plan_from_publication(self) -> list[Due]:
        """Même plan, d'après le seul calendrier publié : aucune requête, aucune donnée locale."""
        manifest = self.releases.current()
        seasons = {*manifest.seasons, *(item.season for item in manifest.partitions)} if manifest else set()
        if not seasons:
            return []
        events = self._published_season(max(seasons)).events
        return self._due(
            [Scheduled.planned(item.event_id, item.race_start_utc, item.qualifying_start_utc) for item in events]
        )

    def _due(self, calendar: list[Scheduled], **options: Any) -> list[Due]:
        partitions = list(self._partitions().values())
        return plan_refresh(calendar, partitions, self.collector.now(), self.settings.pipeline, **options)

    def _is_late(self, calendar: list[Scheduled], data: SeasonData) -> bool:
        known = self._season_rows("R", data.season).keys()
        settle = timedelta(hours=self.settings.pipeline["refresh"]["settle_h"])
        now = self.collector.now()
        return any("R" in item.finished(now, settle) and item.event_id not in known for item in calendar)

    def corrections(self, season: int) -> frozenset[str]:
        """Grands Prix publiés dont un résultat a changé chez le fournisseur depuis."""
        rows = {code: self._season_rows(code, season) for code in RESULT_TABLES}
        corrected = set()
        for partition in self._partitions().values():
            if partition.season != season:
                continue
            # Une séance absente des résultats de la saison y est en retard, elle n'est pas corrigée.
            found = {code: rows[code][partition.event_id] for code in RESULT_TABLES if partition.event_id in rows[code]}
            files = [self._published(partition, code) for code in partition.sessions if code in found]
            current = {f"{code}|{driver}": row for code in found for driver, row in found[code].items()}
            if differences := result_differences(files, current):
                corrected.add(partition.event_id)
                self.journal.write("correction_detected", event_id=partition.event_id, differences=differences[:20])
        return frozenset(corrected)

    def _season_rows(self, code: str, season: int) -> dict[str, dict[str, dict[str, Any]]]:
        """Résultats de la saison en Silver, par Grand Prix puis par pilote."""
        frame = self.pipeline.lake.read(RESULT_TABLES[code], season=season)
        if code == "R":
            frame = frame.filter(pl.col("session_code") == "R")
        found: dict[str, dict[str, dict[str, Any]]] = {}
        for row in frame.iter_rows(named=True):
            found.setdefault(row["event_id"], {})[row["driver_id"]] = row
        return found

    # Construction et contrôles

    def build(self) -> Path:
        with self.journal.stage("gold"):
            return build_gold(self.settings)

    def check(self, subject: str) -> QualityReport:
        """`subject` : `evt_AAAAMMJJ` ou `season_AAAA`."""
        with connect(self.settings.gold_path, read_only=True) as gold:
            if subject.startswith("season_"):
                report = run_season_checks(gold, int(subject.removeprefix("season_")))
            else:
                report = run_checks(gold, subject, self.settings.pipeline["quality"])
        write_json(self.settings.quality_dir / f"{subject}.json", report.as_dict())
        self.journal.write("quality", subject=subject, completeness_pct=report.completeness_pct, **report.counts())
        return report

    # Publication

    def publish(self, events: list[str]) -> PublicationResult:
        """Contrôle puis publie ces Grands Prix et tout le catalogue. Un seul contrôle bloquant arrête tout."""
        with self.journal.stage("publication"):
            return self._publish(events)

    def _publish(self, events: list[str]) -> PublicationResult:
        # Les fichiers de saison portent sur tous les Grands Prix en ligne : sans le détail de l'un d'eux dans Silver,
        # ils seraient recalculés avec des trous, sans qu'aucun contrôle n'échoue.
        if lost := self._partitions().keys() - set(self._local_events()):
            raise PublicationRejected(
                f"Détail absent de Silver pour {len(lost)} Grand(s) Prix en ligne, dont {min(lost)}. "
                "Le reconstruire : corde export --from-bronze"
            )
        with connect(self.settings.gold_path, read_only=True) as gold:
            seasons = CatalogExporter(gold, self.settings).seasons
        reports = {subject: self.check(subject) for subject in [*(f"season_{year}" for year in seasons), *events]}
        for report in reports.values():
            if report.blocking:
                raise QualityBlocked(report)
        with connect(self.settings.gold_path, read_only=True) as gold:
            exporter = EventExporter(gold, self.settings)
            partitions = [exporter.partition(event) for event in events]
            files = {}
            for event in events:
                files |= exporter.event_files(event, reports[event])
            online = self._partitions() | {item.event_id: item for item in partitions}
            files |= CatalogExporter(gold, self.settings).files(
                {name: list(item.sessions) for name, item in online.items()}
            )
        result = self.releases.publish(files, partitions)
        self.journal.write(
            "published" if result.is_new else "publication_unchanged",
            publication_id=result.manifest.publication_id,
            events=events,
        )
        return result

    def publish_authorized(self) -> tuple[PublicationResult, dict[str, int]]:
        """Trie la publication en cours selon les droits consignés. Refuse s'il n'y en a aucun."""
        with self.journal.stage("public"):
            result, withheld = prepare_public(self.settings, self.collector.now)
        self.journal.write("public_prepared", publication_id=result.manifest.publication_id, withheld=withheld)
        return result, withheld

    def refresh(self, data: SeasonData, due: list[Due]) -> Refreshed:
        """Le catalogue est publié même sans Grand Prix à traiter : calendrier et classements changent aussi."""
        done = Refreshed()
        self._process(done, data, due)
        if not done.results:
            self._publish_into(done, [])
        return done

    def backfill(self, data: SeasonData, due: list[Due]) -> Refreshed:
        """Reprise d'historique par lot : tout est collecté, puis Gold est construit et publié une seule fois.

        Un Grand Prix en échec ou refusé par les contrôles n'empêche pas les autres. Une interruption ne perd rien : les
        réponses déjà reçues sont en Bronze et la commande suivante ne redemande que le reste.
        """
        done = Refreshed()
        loaded = self._process(done, data, due, publish=False)
        self.build()
        valid = []
        for event in loaded:
            report = self.check(event)
            if report.blocking:
                self._failed(done, event, QualityBlocked(report))
            else:
                valid.append(event)
        self._publish_into(done, valid, build=False)
        return done

    def _process(self, done: Refreshed, data: SeasonData, due: list[Due], *, publish: bool = True) -> list[str]:
        """Traite chaque Grand Prix séparément : l'échec de l'un n'empêche pas les autres d'être publiés."""
        online, loaded = self._partitions(), []
        for item in due:
            known = online.get(item.event_id)
            try:
                self.pipeline.load_event(
                    data,
                    item.race_date,
                    item.sessions,
                    self._featured(known),
                    is_published=bool(known) and set(item.sessions) <= set(known.sessions),
                    force=item.sessions if item.reason == CORRECTED else (),
                )
            except (AccessRestricted, NotYetAvailable) as error:
                self.journal.write("deferred", event_id=item.event_id, error=str(error))
                done.deferred.append(f"{item.event_id} : {error}")
                if isinstance(error, AccessRestricted):
                    break  # OpenF1 réserve toutes ses données aux abonnés pendant une séance en direct
            except Exception as error:
                self._failed(done, item.event_id, error)
            else:
                loaded.append(item.event_id)
                if publish:
                    self._publish_into(done, [item.event_id])
        return loaded

    def _publish_into(self, done: Refreshed, events: list[str], *, build: bool = True) -> None:
        try:
            if build:
                self.build()
            done.results.append(self.publish(events))
        except Exception as error:
            self._failed(done, ", ".join(events) or "catalogue", error)

    def _failed(self, done: Refreshed, subject: str, error: Exception) -> None:
        self.journal.write("event_failed", event_id=subject, error=f"{type(error).__name__}: {error}")
        done.failures.append(f"{subject} : {type(error).__name__} : {error}")

    def export(self, *, from_bronze: bool = False) -> PublicationResult:
        """Recalcule tous les exports. `from_bronze` : refait aussi Silver, par exemple après une évolution du code."""
        online = self._partitions()
        if from_bronze:
            local = {path.parent.name.removeprefix("event="): path for path in self.pipeline.lake.files("session")}
            for event in sorted(local.keys() | online.keys()):
                race_date, item = date.fromisoformat(event.removeprefix("evt_")), online.get(event)
                self.load_history(race_date.year)
                self.pipeline.load_event(
                    self.pipeline.load_season(race_date.year),
                    race_date,
                    list(item.sessions) if item else pl.read_parquet(local[event])["code"].to_list(),
                    self._featured(item),
                    is_published=bool(item),
                )
        self.build()
        return self.publish([event for event in self._local_events() if event in online])

    def maintain(self) -> tuple[Refreshed, list[QualityReport]]:
        """Entretien : Bronze vérifié, saisons relues chez le fournisseur, corrections reprises, contrôles rejoués."""
        damaged = self.collector.verify_bronze()
        self.journal.write("bronze_verified", damaged=damaged)
        done = Refreshed(failures=[f"Bronze altéré : {path}" for path in damaged])
        for season in range(self.settings.pipeline["history"]["first_season"], self.collector.now().year + 1):
            try:
                data = self.pipeline.load_season(season, force=True)
            except Exception as error:  # une saison illisible n'empêche pas de vérifier les autres
                self._failed(done, f"season_{season}", error)
                continue
            due = self._due(read_calendar(data.raw["races"]), corrected=self.corrections(season))
            self._process(done, data, due)
        if not done.results:
            self._publish_into(done, [])
        return done, [self.check(event) for event in self._local_events()]

    def _local_events(self) -> list[str]:
        return sorted(path.parent.name.removeprefix("event=") for path in self.pipeline.lake.files("session"))

    def coverage(self) -> dict[str, Any]:
        return describe_coverage(self.settings, self._partitions().keys(), self.collector.now())

    # État publié

    def _partitions(self) -> dict[str, Partition]:
        manifest = self.releases.current()
        return {item.event_id: item for item in manifest.partitions} if manifest else {}

    def _published_season(self, season: int) -> SeasonFile:
        path = self.releases.current_folder() / "v1" / "seasons" / str(season) / "season.json"
        return SeasonFile.model_validate_json(path.read_bytes())

    def _published(self, partition: Partition, code: str) -> RaceFile | QualifyingFile:
        model = RaceFile if code == "R" else QualifyingFile
        return model.model_validate_json((self._folder(partition) / code / "results.json").read_bytes())

    def _folder(self, partition: Partition) -> Path:
        return self.releases.current_folder() / "v1" / "seasons" / str(partition.season) / partition.event_id

    def _featured(self, partition: Partition | None) -> list[str] | None:
        """Pilotes de la comparaison déjà en ligne : une mise à jour garde la même."""
        path = self._folder(partition) / "Q" / "telemetry.json" if partition else None
        if not path or not path.exists():
            return None
        event = EventFile.model_validate_json((self._folder(partition) / "event.json").read_bytes())
        codes = {entry.driver_id: entry.code for session in event.sessions for entry in session.entries}
        return [codes[trace.driver_id] for trace in TelemetryFile.model_validate_json(path.read_bytes()).traces]

    def freshness(self, now: datetime | None = None, max_lag_h: float | None = None) -> Freshness:
        """Compare la publication au calendrier publié et à celui de la dernière actualisation.

        Le second est indispensable en début de saison : la nouvelle année n'est pas encore publiée.
        """
        manifest = self.releases.current()
        calendar: dict[str, tuple[str, str, datetime]] = {}
        for season in {item.season for item in manifest.partitions} if manifest else ():
            for event in self._published_season(season).events:
                calendar[event.event_id] = (event.event_id, event.name, event.race_start_utc)
        for path in self.pipeline.lake.files("event"):
            for row in pl.read_parquet(path).select("event_id", "name", "race_start_utc").iter_rows():
                calendar[row[0]] = row
        hours = max_lag_h if max_lag_h is not None else self.settings.pipeline["publication"]["max_lag_h"]
        return assess_freshness(manifest, list(calendar.values()), now or self.collector.now(), timedelta(hours=hours))


def replay(settings: Settings, race_date: date, sessions: list[str], as_of: datetime, into: Path) -> PublicationResult:
    """Refait un calcul passé avec les réponses connues à l'instant `as_of`, dans un dossier séparé."""
    isolated = replace(
        settings, data_dir=into / "data", publication_dir=into / "publication", bronze_source=settings.bronze_dir
    )
    engine = Engine(isolated, as_of=as_of, now=lambda: as_of)
    event = engine.ingest(race_date, sessions)
    engine.build()
    return engine.publish([event])
