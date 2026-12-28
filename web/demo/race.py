"""Un week-end simulé : qualifications en trois phases, puis course avec relais, arrêts, neutralisations et abandons.

Chaque tour vaut le temps du circuit, plus la voiture, le pilote, la gomme et son âge, le carburant et le hasard. Les
voitures ne se gênent pas entre elles : le trafic n'est pas simulé, et la documentation le dit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from random import Random

from world import CARS, DRIVERS, Circuit, Race

# Gain au tour (en %) et perte par tour d'usure (en ms) de chaque gomme.
TYRES = {"SOFT": (-0.62, 82), "MEDIUM": (-0.28, 52), "HARD": (0.0, 33), "INTERMEDIATE": (4.4, 30)}
FUEL_MS = 48  # gain par tour en brûlant du carburant


@dataclass
class RaceLap:
    number: int
    time_ms: int
    sectors: tuple[int, int, int]
    compound: str
    age: int
    stint: int
    status: str = "green"
    is_in: bool = False
    is_out: bool = False


@dataclass
class Stop:
    lap: int
    lane_ms: int
    still_ms: int
    status: str


@dataclass
class Car:
    driver: str
    team: str
    grid: int = 0
    laps: list[RaceLap] = field(default_factory=list)
    stints: list[tuple[str, int, int, int]] = field(default_factory=list)  # gomme, premier, dernier tour, âge
    stops: list[Stop] = field(default_factory=list)
    status: str = "Finished"
    position_text: str = ""
    position: int = 0
    penalty_ms: int = 0
    total_ms: int | None = None


@dataclass
class QualifyingLap:
    time_ms: int
    phase: int
    is_out: bool
    is_in: bool
    is_deleted: bool = False


@dataclass
class Qualifier:
    driver: str
    team: str
    laps: list[QualifyingLap]
    best: list[int | None]
    position: int = 0


def split(time_ms: int, shares: tuple[float, float], rng: Random, spread: float = 0.0012) -> tuple[int, int, int]:
    first = round(time_ms * shares[0] * (1 + rng.gauss(0, spread)))
    second = round(time_ms * (shares[1] - shares[0]) * (1 + rng.gauss(0, spread)))
    return first, second, time_ms - first - second


def form(season: int, entries: list[tuple[str, str]], rng: Random) -> dict[str, float]:
    """Retard de chaque pilote ce week-end, en % : voiture, pilote, affinité avec le circuit et forme du jour."""
    affinity = {team: rng.gauss(0, 0.10) for team in sorted({team for _, team in entries})}
    return {
        driver: CARS[season][team] + affinity[team] + 1.5 * DRIVERS[driver].skill + rng.gauss(0, 0.09)
        for driver, team in entries
    }


def qualify(entries: list[tuple[str, str]], level: dict[str, float], base_ms: float, rng: Random) -> list[Qualifier]:
    """Seize voitures en Q1, douze en Q2, huit en Q3, deux tentatives par phase."""
    cars = [Qualifier(driver, team, [], [None, None, None]) for driver, team in entries]
    running, ranked = cars, []
    for phase, kept in ((1, 12), (2, 8), (3, 0)):
        evolution = 1 - 0.0035 * (phase - 1)  # la piste s'améliore
        for car in running:
            for _ in range(2):
                pace = base_ms * evolution * (1 + (level[car.driver] + abs(rng.gauss(0, 0.16))) / 100)
                car.laps.append(QualifyingLap(round(pace * rng.uniform(1.28, 1.42)), phase, True, False))
                car.laps.append(QualifyingLap(round(pace), phase, False, False))
                car.laps.append(QualifyingLap(round(pace * rng.uniform(1.3, 1.45)), phase, False, True))
            flying = [lap for lap in car.laps if lap.phase == phase and not lap.is_out and not lap.is_in]
            if phase == 1 and rng.random() < 0.09:  # sortie de piste sur le meilleur tour
                min(flying, key=lambda lap: lap.time_ms).is_deleted = True
            car.best[phase - 1] = min(lap.time_ms for lap in flying if not lap.is_deleted)
        running = sorted(running, key=lambda car: car.best[phase - 1])  # type: ignore[arg-type, return-value]
        ranked = running[kept:] + ranked
        running = running[:kept]
    for position, car in enumerate(ranked, 1):
        car.position = position
    return ranked


def _plan(race: Race, circuit: Circuit, rng: Random) -> list[tuple[str, int]]:
    """Gommes et derniers tours des relais prévus."""
    total = circuit.laps
    if race.wet:
        change = round(total * rng.uniform(0.36, 0.5))
        return [("INTERMEDIATE", change), (rng.choice(("MEDIUM", "MEDIUM", "SOFT", "HARD")), total)]
    if rng.random() < 0.28 + 0.34 * (circuit.wear - 0.7):  # deux arrêts, plus tentants quand la gomme souffre
        first, second = round(total * rng.uniform(0.22, 0.32)), round(total * rng.uniform(0.55, 0.68))
        return [(rng.choice(("SOFT", "MEDIUM")), first), ("HARD", second), (rng.choice(("MEDIUM", "SOFT")), total)]
    start = rng.choice(("MEDIUM", "MEDIUM", "MEDIUM", "HARD", "SOFT"))
    change = {"SOFT": (0.28, 0.4), "MEDIUM": (0.4, 0.55), "HARD": (0.55, 0.68)}[start]
    return [(start, round(total * rng.uniform(*change))), ("MEDIUM" if start == "HARD" else "HARD", total)]


def run(race: Race, circuit: Circuit, grid: list[tuple[str, str]], level: dict[str, float], base_ms: float,
        shares: tuple[float, float], rng: Random) -> list[Car]:  # fmt: skip
    cars = [Car(driver, team, place) for place, (driver, team) in enumerate(grid, 1)]
    total = circuit.laps
    race_ms = base_ms * 1.048
    clock = {car.driver: 0 for car in cars}
    plans = {car.driver: _plan(race, circuit, rng) for car in cars}
    neutral = race.safety_car or race.virtual
    if neutral:  # une neutralisation avance une partie des arrêts prévus
        for car in cars:
            plan = plans[car.driver]
            near = [i for i, (_, last) in enumerate(plan[:-1]) if neutral[0] - 5 <= last <= neutral[1] + 6]
            if near and rng.random() < 0.6:
                plan[near[0]] = (plan[near[0]][0], neutral[0] + rng.choice((0, 0, 1)))
    # Abandons : une voiture sur seize en moyenne, et une petite chance de casse supplémentaire.
    ends = {car.driver: total for car in cars}
    for car in cars:
        if rng.random() < 0.065:
            ends[car.driver] = rng.randint(3, total - 4)
    tyre = {car.driver: [0, 0] for car in cars}  # relais en cours, âge du train
    for car in cars:
        car.stints = [(plans[car.driver][0][0], 1, 0, rng.choice((0, 0, 0, 3)))]
        tyre[car.driver][1] = car.stints[0][3]
    for number in range(1, total + 1):
        status = "green"
        if race.safety_car and race.safety_car[0] <= number <= race.safety_car[1]:
            status = "sc"
        elif race.virtual and race.virtual[0] <= number <= race.virtual[1]:
            status = "vsc"
        running = [car for car in cars if ends[car.driver] >= number]
        for car in running:
            plan, (stint, age) = plans[car.driver], tyre[car.driver]
            compound = plan[stint][0]
            gain, wear = TYRES[compound]
            time = race_ms * (1 + (0.82 * level[car.driver] + gain) / 100)
            time += wear * circuit.wear * age * (1 + 0.012 * age) - FUEL_MS * (number - 1)
            time += rng.gauss(0, DRIVERS[car.driver].noise_ms) + (rng.expovariate(1 / 500) if rng.random() < 0.05 else 0)
            if race.wet and compound == "INTERMEDIATE":
                time += 900 * abs(number / total - 0.18)  # piste qui sèche
            if number == 1:
                time += 4600 + 330 * car.grid + rng.gauss(0, 350)
            is_out = number > 1 and car.laps[-1].is_in
            is_in = stint < len(plan) - 1 and plan[stint][1] == number and number < ends[car.driver]
            lane = still = 0
            if is_in:
                still = round(rng.gauss(2350, 180) + (rng.expovariate(1 / 1800) if rng.random() < 0.12 else 0))
                lane = round(circuit.pit_loss_ms * (0.62 if status == "sc" else 1) + still - 2300 + rng.gauss(0, 160))
                time += 0.32 * lane
                car.stops.append(Stop(number, lane, still, status))
            if is_out:
                time += 0.66 * car.stops[-1].lane_ms
            if status == "vsc":
                time *= 1.31
            car.laps.append(RaceLap(number, round(time), (0, 0, 0), compound, age, stint + 1, status, is_in, is_out))
            tyre[car.driver][1] += 1
            if is_in:
                car.stints[-1] = (*car.stints[-1][:2], number, car.stints[-1][3])
                fresh = rng.choice((0, 0, 0, 2))
                car.stints.append((plan[stint + 1][0], number + 1, 0, fresh))
                tyre[car.driver] = [stint + 1, fresh]
        if status == "sc":  # le peloton se regroupe derrière la voiture de sécurité
            running.sort(key=lambda car: clock[car.driver])
            slow = round(race_ms * 1.34)
            head = min(clock[car.driver] for car in running) + slow
            for rank, car in enumerate(running):
                lost = sum(stop.lane_ms for stop in car.stops if stop.lap == number)
                wanted = head + 1150 * rank - clock[car.driver] + lost
                car.laps[-1].time_ms = max(round(race_ms * 1.12), wanted)
        for car in running:
            clock[car.driver] += car.laps[-1].time_ms
            car.laps[-1].sectors = split(car.laps[-1].time_ms, shares, rng)
    _classify(cars, ends, total, rng)
    return cars


def _classify(cars: list[Car], ends: dict[str, int], total: int, rng: Random) -> None:
    finishers = [car for car in cars if ends[car.driver] == total]
    finish = min(sum(lap.time_ms for lap in car.laps) for car in finishers)
    for car in cars:
        clock, kept = 0, []
        for lap in car.laps:  # le drapeau tombe : chacun termine le tour commencé
            if clock > finish:
                break
            kept.append(lap)
            clock += lap.time_ms
        car.laps = kept
        done = len(kept)
        car.stops = [stop for stop in car.stops if stop.lap < done]
        car.stints = [(tyre, first, min(last or done, done), age) for tyre, first, last, age in car.stints if first <= done]
        if car.driver not in {other.driver for other in finishers}:
            car.status, car.position_text = "Retired", "R"
        else:
            car.status = "Finished" if done == total else "Lapped"
            car.total_ms = clock if done == total else None
    if len(finishers) > 6 and rng.random() < 0.5:  # pénalité de cinq secondes, ajoutée après l'arrivée
        unlucky = rng.choice([car for car in finishers if car.total_ms])
        unlucky.penalty_ms = 5000
        unlucky.total_ms += 5000  # type: ignore[operator]
    order = sorted(finishers, key=lambda car: (-len(car.laps), sum(lap.time_ms for lap in car.laps) + car.penalty_ms))
    lost = sorted((car for car in cars if car not in finishers), key=lambda car: -len(car.laps))
    for position, car in enumerate([*order, *lost], 1):
        car.position = position
        car.position_text = car.position_text or str(position)
