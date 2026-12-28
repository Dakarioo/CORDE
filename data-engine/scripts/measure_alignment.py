"""Compare les façons d'aligner deux tours, sur des instants connus : les fins de secteur chronométrées.

    uv run python scripts/measure_alignment.py

Chaque méthode doit deviner à quel instant la voiture B franchit la fin d'un secteur, sans utiliser ce chronométrage.
L'erreur est la différence avec l'instant mesuré. Toutes les qualifications chargées servent, face au meilleur tour.
La correction d'horloge est recalculée sans la ligne à deviner, sinon elle connaîtrait déjà la réponse.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from dataclasses import replace
from statistics import median

from corde.analytics.clock import clock_offsets, coordinate_delta, shift
from corde.analytics.gold import Run, connect, load_runs
from corde.analytics.statistics import quantile
from corde.analytics.telemetry import NotEnoughSamples, _Profile, held_out_errors
from corde.config import Settings

MAX_GAP_MS = 1500
METHODS = (
    "Même part du temps du tour",
    "Même distance en mètres",
    "Même part de la distance",
    "Distance calée sur les autres repères",
    "Distance calée, horloges corrigées (méthode retenue)",
    "Coordonnées seules",
    "Coordonnées seules, horloges corrigées",
    "Méthode retenue, tours à secteur incohérent écartés",
)


def raw_errors(first: Run, second: Run, line: int) -> dict[str, float | None]:
    a, b = _Profile(first.lap, MAX_GAP_MS), _Profile(second.lap, MAX_GAP_MS)
    start, truth = first.lap.sector_ends_ms[line], second.lap.sector_ends_ms[line]
    distance = a.distance_at(start)
    guesses = {
        METHODS[0]: start * second.lap.lap_time_ms / first.lap.lap_time_ms,
        METHODS[1]: b.moment_at(distance),
        METHODS[2]: b.moment_at(distance * b.length / a.length),
    }
    return {name: guess - truth for name, guess in guesses.items()}


def anchored_errors(first: Run, second: Run, line: int, names: tuple[str, str]) -> dict[str, float | None]:
    start, truth = first.lap.sector_ends_ms[line], second.lap.sector_ends_ms[line]
    delta = coordinate_delta(first.track, second.track, [start])[0]
    return {
        names[0]: held_out_errors([first.lap, second.lap], MAX_GAP_MS)[line],
        names[1]: None if delta is None else start + delta - truth,
    }


def main() -> int:
    settings = Settings.load()
    minimum = settings.pipeline["telemetry"]["clock_min_laps"]
    gold = connect(settings.gold_path, read_only=True)
    flagged = set(
        gold.execute(
            "SELECT session_id, driver_id, lap_number FROM mart_telemetry_sector WHERE NOT is_consistent"
        ).fetchall()
    )
    total: dict[str, list[float]] = defaultdict(list)
    sessions = pairs = refused = 0
    for (event_id,) in gold.execute("SELECT event_id FROM dim_event ORDER BY 1").fetchall():
        runs = [run for run in load_runs(gold, event_id) if run.session_id.endswith("_Q") and run.lap.sector_ends_ms]
        laps = [(run.lap, run.track) for run in runs]
        # Mêmes tours pour toutes les méthodes : ceux dont l'horloge a pu être vérifiée.
        checked = [clock is not None for clock in clock_offsets(laps, minimum)]
        if sum(checked) < 2:
            continue
        sessions += 1
        pairs += sum(checked) - 1
        for line in (0, 1):
            clocks = clock_offsets(laps, minimum, without=line + 1)
            kept = [
                (run, clock) for run, clock, is_kept in zip(runs, clocks, checked, strict=True) if is_kept and clock
            ]
            corrected = [
                replace(run, lap=shift(run.lap, clock.offset_ms), track=run.track.shifted(clock.offset_ms))
                for run, clock in kept
            ]
            for other in range(1, len(kept)):
                try:
                    found = raw_errors(kept[0][0], kept[other][0], line)
                    found |= anchored_errors(kept[0][0], kept[other][0], line, (METHODS[3], METHODS[5]))
                    found |= anchored_errors(corrected[0], corrected[other], line, (METHODS[4], METHODS[6]))
                    pair = {(run.session_id, run.driver_id, run.lap_number) for run in (corrected[0], corrected[other])}
                    if not pair & flagged:
                        found[METHODS[7]] = found[METHODS[4]]
                except NotEnoughSamples:
                    refused += 1  # tour mal couvert : le moteur refuse aussi de le comparer
                    continue
                for name, error in found.items():
                    if error is not None:
                        total[name].append(abs(error))
    print(f"{sessions} séances, {pairs} paires de tours, {refused} comparaisons refusées sur {2 * pairs}\n")
    print("| Méthode | Repères | Erreur médiane | Erreur P90 | Erreur maximale |\n| --- | ---: | ---: | ---: | ---: |")
    for name in METHODS:
        values = total[name]
        cells = (median(values), quantile(values, 0.9), max(values))
        print(f"| {name} | {len(values)} | " + " | ".join(f"{value:.0f} ms" for value in cells) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
