"""Ligne de commande `corde`. Code de sortie 0 : tout va bien ; 1 : échec, la publication en cours est intacte."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from corde.analytics.gold import connect
from corde.config import Settings
from corde.connectors.http import SourceError
from corde.engine import Engine, Refreshed, replay
from corde.ingestion.collect import IncompletePages, MissingOffline
from corde.ingestion.event import NotYetAvailable, SessionMissing, UnknownEvent
from corde.ingestion.f1db import F1dbEngine, NotCollected
from corde.models.raw import SchemaChanged
from corde.performance import NoData, PerformanceEngine, UnknownSubject
from corde.performance.commands import ANALYSES, ANALYSES_HELP, run_analysis
from corde.quality.checks import QualityReport
from corde.reporting import write_report
from corde.storage.archive import write_archive
from corde.storage.files import write_atomic
from corde.storage.lake import SchemaMismatch
from corde.storage.lock import AlreadyRunning, exclusive
from corde.transformations.identity import IdentityConflict
from corde.web_exports.contracts import outdated_contracts, write_contracts
from corde.web_exports.public import history_due
from corde.web_exports.release import PublicationRejected, PublicationResult, ReleaseStore

EXPECTED_ERRORS = (
    SourceError,
    SchemaChanged,
    SchemaMismatch,
    IncompletePages,
    MissingOffline,
    IdentityConflict,
    UnknownEvent,
    UnknownSubject,
    NoData,
    NotYetAvailable,
    SessionMissing,
    NotCollected,
    PublicationRejected,
    AlreadyRunning,
)
Action = Callable[[Engine, argparse.Namespace], int]


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        # Console : encodage du terminal. Redirection : UTF-8, sinon Windows écrirait en cp1252.
        stream.reconfigure(encoding=None if stream.isatty() else "utf-8", errors="replace")  # type: ignore[union-attr]
    arguments = _parser().parse_args(argv)
    settings = Settings.load()
    try:
        return arguments.run(settings, arguments)
    except EXPECTED_ERRORS as error:
        print(f"ÉCHEC ({type(error).__name__}) : {error}", file=sys.stderr)
        return 1


def _recorded(action: Action) -> Callable[[Settings, argparse.Namespace], int]:
    """Commande qui modifie les données : seule à écrire, consignée au journal, suivie d'un bilan."""

    def run(settings: Settings, arguments: argparse.Namespace) -> int:
        with exclusive(settings.data_dir):
            engine = Engine(settings, offline=getattr(arguments, "offline", False))
            start, failure = time.perf_counter(), None
            try:
                return_code = action(engine, arguments)
            except Exception as error:
                return_code, failure = 1, f"{type(error).__name__}: {error}"
                raise
            finally:
                engine.journal.write(
                    "run",
                    command=arguments.command,
                    exit_code=return_code,
                    elapsed_ms=round((time.perf_counter() - start) * 1000),
                    error=failure,
                )
                write_report(engine)
            return return_code

    return run


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="corde", description="Moteur de données CORDE")
    commands = parser.add_subparsers(dest="command", required=True, metavar="commande")

    def command(name: str, run: Any, text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text, description=text)
        sub.set_defaults(run=run)
        return sub

    def network(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--offline", action="store_true", help="n'utiliser que les réponses déjà en Bronze")
        sub.add_argument("--force", action="store_true", help="redemander même ce qui est en cache")

    def race_date(sub: argparse.ArgumentParser) -> None:
        sub.add_argument(
            "--race-date", type=date.fromisoformat, required=True, help="date UTC de la course, AAAA-MM-JJ"
        )

    def race(sub: argparse.ArgumentParser) -> None:
        race_date(sub)
        sub.add_argument("--sessions", type=_sessions, default=["Q", "R"], help="Q, R ou Q,R")

    demo = command("demo", _recorded(_demo), "Preuve de fonctionnement complète décrite dans config/demo.toml")
    network(demo)

    run = command("run", _recorded(_run), "Collecte, construit, contrôle et publie un Grand Prix")
    race(run)
    run.add_argument("--compare", type=_codes, help="deux codes pilotes, par exemple ANT,RUS (défaut : première ligne)")
    run.add_argument("--no-publish", action="store_true", help="s'arrêter après les contrôles")
    network(run)

    refresh = command("refresh", _recorded(_refresh), "Actualisation incrémentale : seulement ce qui manque ou change")
    refresh.add_argument("--season", type=int, default=datetime.now(UTC).year)
    refresh.add_argument("--backfill", action="store_true", help="remonter aussi aux Grands Prix anciens manquants")
    refresh.add_argument("--max-events", type=int, help="nombre maximal de Grands Prix pour cette exécution")
    refresh.add_argument("--dry-run", action="store_true", help="afficher le plan sans collecter les Grands Prix")

    telemetry = command("telemetry", _recorded(_telemetry), "Ajoute la télémétrie de tours choisis, en course aussi")
    race_date(telemetry)
    telemetry.add_argument("--session", choices=["Q", "R"], required=True)
    telemetry.add_argument(
        "--laps", type=_laps, required=True, help="CODE:TOUR séparés par une virgule : ANT:12,RUS:14"
    )
    network(telemetry)

    history = command("f1db", _f1db, "Charge la dernière version de F1DB et construit la chaîne historique")
    history.add_argument("--tag", help="version précise, par exemple v2026.22.0 (défaut : dernière version stable)")
    history.add_argument("--offline", action="store_true", help="n'utiliser que les archives déjà en Bronze")
    history.add_argument(
        "--due", action="store_true", help="dire seulement si une nouvelle version est à traiter, sans rien charger"
    )

    command("rights", _rights, "Droits de mise en ligne des données de chaque source")
    command("public", _recorded(_public), "Prépare les seuls exports que les droits permettent de mettre en ligne")
    command("coverage", _coverage, "Couverture par saison : chargé, publié, manquant, coût estimé du reste (JSON)")

    analyze = command("analyze", _analyze, "Analyse de performance, en JSON")
    analyze.add_argument("analysis", choices=sorted(ANALYSES))
    analyze.add_argument("options", nargs="*", type=_option, metavar="nom=valeur", help=ANALYSES_HELP)
    analyze.add_argument("--output", type=Path, help="fichier à écrire au lieu de la sortie standard")

    command("maintain", _recorded(_maintain), "Entretien : corrections anciennes, intégrité de Bronze, contrôles")

    export = command("export", _recorded(_export), "Recalcule Gold et tous les exports, sans aucune requête")
    export.add_argument("--from-bronze", action="store_true", help="refaire aussi Silver, après une évolution du code")
    export.add_argument(
        "--online", dest="offline", action="store_false", help="redemander aux fournisseurs ce qui manque en Bronze"
    )

    again = command("replay", _replay, "Refait un calcul passé avec les réponses connues à une date donnée")
    race(again)
    again.add_argument("--as-of", type=_instant, required=True, help="instant UTC, AAAA-MM-JJTHH:MM:SS")
    again.add_argument("--into", type=Path, required=True, help="dossier de sortie, distinct des données du moteur")

    command("due", _due, "Grands Prix à traiter d'après le seul calendrier publié, sans aucune requête")

    fresh = command("freshness", _freshness, "Vérifie que la dernière course est en ligne ; code 1 sinon")
    fresh.add_argument("--max-lag-h", type=float)

    status = command("status", _status, "Bilan : sources, fraîcheur, qualité, taille des exports")
    status.add_argument("--tests", type=Path, help="résultats JUnit à joindre au bilan")

    rollback = command("rollback", _rollback, "Remet en service une publication conservée")
    rollback.add_argument("publication_id")

    contracts = command("contracts", _contracts, "Écrit les JSON Schema dans contracts/v1")
    contracts.add_argument("--check", action="store_true", help="vérifier sans écrire ; code 1 s'ils sont périmés")

    command("archive", _archive, "Crée une archive de Bronze, Silver et du journal")
    return parser


def _codes(text: str) -> list[str]:
    return [part.strip().upper() for part in text.split(",")]


def _sessions(text: str) -> list[str]:
    codes = _codes(text)
    if set(codes) - {"Q", "R"}:
        raise argparse.ArgumentTypeError("séances admises : Q et R")
    return codes


def _laps(text: str) -> list[tuple[str, int]]:
    try:
        return [(code, int(lap)) for code, lap in (part.split(":") for part in _codes(text))]
    except ValueError:
        raise argparse.ArgumentTypeError("tours attendus sous la forme ANT:12,RUS:14") from None


def _option(text: str) -> tuple[str, str]:
    name, found, value = text.partition("=")
    if not found:
        raise argparse.ArgumentTypeError(f"`{text}` : écrire nom=valeur")
    return name, value


def _instant(text: str) -> datetime:
    moment = datetime.fromisoformat(text)
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _run(engine: Engine, arguments: argparse.Namespace) -> int:
    forced = arguments.sessions if arguments.force else ()
    event = engine.ingest(arguments.race_date, arguments.sessions, arguments.compare, force=forced)
    engine.build()
    result = None if arguments.no_publish else engine.publish([event])
    report = engine.check(event)
    _show_quality(report)
    _show_collection(engine)
    if result:
        _show_publication(result)
    return 1 if report.blocking else 0


def _demo(engine: Engine, arguments: argparse.Namespace) -> int:
    scope = engine.settings.demo
    forced = scope["sessions"] if arguments.force else ()
    event = engine.ingest(scope["race_date"], scope["sessions"], scope["compare"], force=forced)
    engine.build()
    result = engine.publish([event])
    _show_indicators(engine.settings, event, scope["compare"])
    _show_quality(engine.check(event))
    _show_collection(engine)
    _show_publication(result)
    return 0


def _refresh(engine: Engine, arguments: argparse.Namespace) -> int:
    data, due = engine.plan(arguments.season, backfill=arguments.backfill)
    limit = arguments.max_events or engine.settings.pipeline["refresh"]["max_events"]
    print(f"{len(due)} Grand(s) Prix à traiter, {min(len(due), limit)} pour cette exécution")
    _show_due(due[:limit])
    if arguments.dry_run:
        return 0
    process = engine.backfill if arguments.backfill else engine.refresh
    return _show_refreshed(engine, process(data, due[:limit]))


def _telemetry(engine: Engine, arguments: argparse.Namespace) -> int:
    requested = [(arguments.session, code, lap) for code, lap in arguments.laps]
    event = engine.ingest(arguments.race_date, [arguments.session], laps=requested)
    engine.build()
    _show_quality(engine.check(event))
    _show_collection(engine)
    return 0


def _rights(settings: Settings, _: argparse.Namespace) -> int:
    for name, source in settings.sources.items():
        opened = [category for category in settings.categories if source.allows(category)]
        print(f"{name} : {'autorisée pour ' + ', '.join(opened) if opened else 'BLOQUÉE'}. {source.redistribution}")
        if opened and source.authorization:
            proof = source.authorization
            print(f"  preuve : {proof.reference} ({proof.obtained_on}, relue par {proof.verified_by})")
    entire, base = settings.can_publish_data, settings.public_base
    scope = {
        "complete": "complète" if entire else "partielle, triée selon les catégories accordées",
        "f1db": "historique seulement, d'après F1DB",
        "jolpica": "partielle, résultats et statistiques de Jolpica",
        None: "bloquée, droits non établis",
    }
    print(f"Mise en ligne : {scope[base]}")
    _output("public", entire)  # la publication entière peut quitter le dépôt
    _output("authorized", base in ("complete", "jolpica"))  # ses exports autorisés aussi, triés par `corde public`
    _output("history", base == "f1db")  # les exports autorisés viennent de la chaîne F1DB
    return 0


def _f1db(settings: Settings, arguments: argparse.Namespace) -> int:
    """Chaîne autonome : ni client, ni fichier, ni journal des autres fournisseurs."""
    engine = F1dbEngine(settings)
    if arguments.due:
        release = engine.latest()
        reason = history_due(settings, release.version)
        print(f"F1DB {release.tag}, publiée le {release.published_at:%d/%m/%Y} : {reason or 'déjà en place'}")
        _output("due", bool(reason))
        _output("version", release.tag)
        return 0
    with exclusive(engine.settings.data_dir):
        stored = engine.collect(arguments.tag, offline=arguments.offline)
        seasons = engine.build()
        reports = engine.check()
    print(f"F1DB {stored.tag}, SHA-256 {stored.meta['sha256']}, collectée le {stored.collected_at:%d/%m/%Y}")
    print(f"{len(seasons)} saisons, de {seasons[0]} à {seasons[-1]}")
    for report in reports:
        if any(result.status in ("warn", "fail") for result in report.results):
            print(f"\n{report.subject}", end="")
            _show_quality(report)
    return 1 if any(report.blocking for report in reports) else 0


def _public(engine: Engine, _: argparse.Namespace) -> int:
    result, withheld = engine.publish_authorized()
    _show_publication(result)
    for kind, count in sorted(withheld.items()):
        print(f"  retenu : {count} {kind} ({engine.settings.category_of(kind)})")
    return 0


def _output(name: str, value: bool) -> None:
    """Transmet une décision au workflow GitHub Actions en cours, s'il y en a un."""
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as handle:
            handle.write(f"{name}={'true' if value else 'false'}\n")


def _coverage(settings: Settings, _: argparse.Namespace) -> int:
    print(json.dumps(Engine(settings).coverage(), ensure_ascii=False, indent=2))
    return 0


def _analyze(settings: Settings, arguments: argparse.Namespace) -> int:
    """Une analyse en JSON : la même que rendent les méthodes de `PerformanceEngine`."""
    options = {name: value for name, value in arguments.options}
    with PerformanceEngine.open(settings) as performance:
        text = run_analysis(performance, arguments.analysis, options).model_dump_json(indent=2)
    if arguments.output:
        write_atomic(arguments.output, text.encode())
        print(arguments.output)
    else:
        print(text)
    return 0


def _maintain(engine: Engine, _: argparse.Namespace) -> int:
    done, reports = engine.maintain()
    for report in reports:
        _show_quality(report)
    code = _show_refreshed(engine, done)
    return 1 if any(report.blocking for report in reports) else code


def _export(engine: Engine, arguments: argparse.Namespace) -> int:
    _show_publication(engine.export(from_bronze=arguments.from_bronze))
    return 0


def _replay(settings: Settings, arguments: argparse.Namespace) -> int:
    into = arguments.into.resolve()
    if into in (settings.data_dir.resolve(), settings.publication_dir.resolve(), settings.root.resolve()):
        print("Le rejeu doit s'écrire hors des données du moteur", file=sys.stderr)
        return 1
    _show_publication(replay(settings, arguments.race_date, arguments.sessions, arguments.as_of, into))
    return 0


def _due(settings: Settings, _: argparse.Namespace) -> int:
    due = Engine(settings).plan_from_publication()
    print(f"{len(due)} Grand(s) Prix à traiter d'après le calendrier publié")
    _show_due(due)
    _output("due", bool(due))
    return 0


def _status(settings: Settings, arguments: argparse.Namespace) -> int:
    print(write_report(Engine(settings), arguments.tests))
    return 0


def _freshness(settings: Settings, arguments: argparse.Namespace) -> int:
    status = Engine(settings).freshness(max_lag_h=arguments.max_lag_h)
    print(("À JOUR : " if status.is_fresh else "EN RETARD : ") + status.message)
    return 0 if status.is_fresh else 1


def _rollback(settings: Settings, arguments: argparse.Namespace) -> int:
    manifest = ReleaseStore(settings).rollback(arguments.publication_id)
    print(f"Publication en service : {manifest.publication_id}")
    return 0


def _contracts(settings: Settings, arguments: argparse.Namespace) -> int:
    folder = settings.root / "contracts" / "v1"
    if arguments.check:
        outdated = outdated_contracts(folder)
        print("Contrats à jour" if not outdated else f"Contrats périmés : {', '.join(outdated)}")
        return 1 if outdated else 0
    print("\n".join(write_contracts(folder)))
    return 0


def _archive(settings: Settings, _: argparse.Namespace) -> int:
    path, digest = write_archive(settings)
    print(f"{path}\n{path.stat().st_size / 1e6:.2f} Mo, SHA-256 {digest}")
    return 0


# --- Affichage --------------------------------------------------------------------------------------


def _time(value: int | None) -> str:
    if value is None:
        return "-"
    minutes, rest = divmod(value, 60_000)
    return f"{minutes}:{rest / 1000:06.3f}"


def _show_due(due: list[Any]) -> None:
    for item in due:
        print(f"  {item.event_id} : {item.reason} ({', '.join(item.sessions)})")


def _show_refreshed(engine: Engine, done: Refreshed) -> int:
    _show_collection(engine)
    for result in done.results:
        _show_publication(result)
    for text in done.deferred:
        print(f"REPORTÉ {text}")
    for failure in done.failures:
        print(f"ÉCHEC {failure}", file=sys.stderr)
    return 1 if done.failures else 0


def _show_indicators(settings: Settings, event: str, codes: list[str]) -> None:
    with connect(settings.gold_path, read_only=True) as gold:
        name = gold.execute("SELECT name || ' ' || season FROM dim_event WHERE event_id = ?", [event]).fetchone()[0]
        print(f"\n{name} : {codes[0]} et {codes[1]}")
        rows = gold.execute(
            """
            SELECT e.code, q.position, q.q1_ms, q.q2_ms, q.q3_ms, w.grid, w.finish, p.best_ms, p.median_ms, p.pace_laps,
                p.detrended_stddev_ms
            FROM fact_entry e JOIN fact_qualifying_result q USING (session_id, driver_id)
            JOIN mart_weekend w ON w.driver_id = e.driver_id AND w.event_id = $event
            JOIN mart_race_pace p ON p.driver_id = e.driver_id AND p.session_id = $event || '_R'
            WHERE e.session_id = $event || '_Q' AND list_contains($codes, e.code) ORDER BY q.position
            """,
            {"event": event, "codes": codes},
        ).fetchall()
        print("  pilote  qualif  Q1        Q2        Q3        grille  arrivée  meilleur  médiane   tours  régularité")
        for code, rank, q1, q2, q3, grid, finish, best, median, laps, spread in rows:
            print(
                f"  {code:<7} {rank:<7} {_time(q1):<9} {_time(q2):<9} {_time(q3):<9} {grid:<7} {finish:<8} "
                f"{_time(best):<9} {_time(median):<9} {laps:<6} {spread} ms"
            )
        print("  (médiane et régularité : tours de course représentatifs uniquement)")


def _show_quality(report: QualityReport) -> None:
    counts = report.counts()
    print(
        f"\nQualité : {counts['pass']} contrôles réussis, {counts['warn']} alerte(s), {counts['fail']} échec(s), "
        f"{counts['info']} constat(s), {counts['not_tested']} sans objet"
    )
    for result in report.results:
        if result.status in ("warn", "fail", "info"):
            print(f"  [{result.status}] {result.description} : {result.failed}/{result.tested} ({result.sample})")


def _show_collection(engine: Engine) -> None:
    outcomes = engine.journal.outcomes
    print(
        f"\nCollecte : {outcomes['fetched_new']} nouvelle(s) réponse(s), {outcomes['fetched_unchanged']} inchangée(s), "
        f"{outcomes['cache_hit']} depuis Bronze, {outcomes['failed']} échec(s)"
    )


def _show_publication(result: PublicationResult) -> None:
    manifest = result.manifest
    raw, packed = (sum(getattr(entry, name) for entry in manifest.files) / 1000 for name in ("bytes", "gzip_bytes"))
    state = "Nouvelle publication" if result.is_new else "Publication inchangée"
    print(f"{state} {manifest.publication_id} : {len(manifest.files)} fichiers, {raw:.0f} ko, {packed:.0f} ko en gzip")


if __name__ == "__main__":
    sys.exit(main())
