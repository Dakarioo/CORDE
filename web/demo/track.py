"""Un circuit et une voiture : tracé, vitesse au tour le plus rapide possible, puis mesures d'un capteur imparfait.

Le calcul est classique : vitesse de passage limitée par l'adhérence, puis une passe vers l'avant (accélération) et une
passe vers l'arrière (freinage). Il ne prétend pas imiter une voiture réelle, seulement donner des courbes cohérentes.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field
from math import atan2, cos, hypot, pi, sin, sqrt, tan
from random import Random

from world import Circuit

STEP = 8.0  # mètres entre deux points du tracé
G = 9.81
POWER = 905.0  # W/kg
DRAG = 0.00112
GEARS = [0, 92, 128, 163, 198, 233, 267, 298]  # km/h, seuil d'entrée de chaque rapport
SWEEP = 2.5  # rayons du fichier `world`, élargis d'autant : des virages de circuit, pas des carrefours
SECTORS = (0.31, 0.69)  # lignes de chronométrage, en part de la longueur


@dataclass(frozen=True)
class Track:
    length: float
    xs: list[float]
    ys: list[float]
    curvature: list[float]
    corners: list[int]  # virage le plus proche de chaque point

    @classmethod
    def build(cls, circuit: Circuit) -> Track:
        scale = 1.0
        for _ in range(12):  # la longueur dépend des rayons, qui restent en mètres : quelques tours suffisent
            points = _outline(circuit.corners, scale)
            length = _length(points)
            scale *= circuit.length_m / length
        count = round(length / STEP)
        step = length / count
        distances = [0.0]
        for a, b in zip(points, points[1:], strict=False):
            distances.append(distances[-1] + hypot(b[0] - a[0], b[1] - a[1]))
        xs, ys, bends, corners = [], [], [], []
        for index in range(count):
            place = index * step
            after = min(bisect_right(distances, place), len(points) - 1)
            a, b = points[after - 1], points[after]
            share = (place - distances[after - 1]) / max(1e-9, distances[after] - distances[after - 1])
            xs.append(a[0] + (b[0] - a[0]) * share)
            ys.append(a[1] + (b[1] - a[1]) * share)
            bends.append(b[2])
            corners.append(b[3])
        # Une voiture entre progressivement dans un virage : la courbure est lissée sur une quarantaine de mètres.
        width = 3
        smooth = [sum(bends[(i + k) % count] for k in range(-width, width + 1)) / (2 * width + 1) for i in range(count)]
        return cls(length, xs, ys, smooth, corners)

    def at(self, distance: float) -> tuple[float, float]:
        place = (distance % self.length) / self.length * len(self.xs)
        index = int(place)
        share = place - index
        a, b = index % len(self.xs), (index + 1) % len(self.xs)
        return self.xs[a] + (self.xs[b] - self.xs[a]) * share, self.ys[a] + (self.ys[b] - self.ys[a]) * share


def _outline(corners: tuple[tuple[float, float, float], ...], scale: float) -> list[tuple[float, float, float, int]]:
    """Lignes droites reliées par des arcs. Chaque point porte la courbure du segment qui y mène et son virage."""
    vertices = [(x * scale, y * scale, r * SWEEP) for x, y, r in corners]
    points: list[tuple[float, float, float, int]] = []
    count = len(vertices)
    for index, (x, y, radius) in enumerate(vertices):
        px, py, _ = vertices[index - 1]
        nx, ny, _ = vertices[(index + 1) % count]
        before, after = atan2(y - py, x - px), atan2(ny - y, nx - x)
        turn = (after - before + pi) % (2 * pi) - pi
        room = 0.48 * min(hypot(x - px, y - py), hypot(nx - x, ny - y))
        radius = min(radius, room / abs(tan(turn / 2)))
        cut = radius * abs(tan(turn / 2))
        side = 1 if turn > 0 else -1
        ax, ay = x - cut * cos(before), y - cut * sin(before)
        cx, cy = ax - side * radius * sin(before), ay + side * radius * cos(before)
        points.append((ax, ay, 0.0, index))
        pieces = max(2, round(abs(turn) * radius / 4))
        for piece in range(1, pieces + 1):
            angle = before + turn * piece / pieces - side * pi / 2
            points.append((cx + radius * cos(angle), cy + radius * sin(angle), 1 / radius, index))
    # Le tour commence au milieu de la ligne droite qui mène au premier sommet.
    last, first = points[-1], points[0]
    start = (last[0] + 0.35 * (first[0] - last[0]), last[1] + 0.35 * (first[1] - last[1]), 0.0, 0)
    return [start, *points, start]


def _length(points: list[tuple[float, float, float, int]]) -> float:
    return sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:], strict=False))


@dataclass(frozen=True)
class Style:
    """Caractère d'une voiture et de son pilote. Les tours obtenus sont ensuite ramenés au temps voulu."""

    grip: float = 1.0
    power: float = 1.0
    braking: float = 1.0
    corners: list[float] = field(default_factory=list)  # écart de vitesse, virage par virage


@dataclass(frozen=True)
class Lap:
    """Tour complet : instant et vitesse à chaque point du tracé, calés sur un temps imposé."""

    track: Track
    time_ms: int
    moments: list[float]  # ms, un de plus que les points
    speeds: list[float]  # m/s
    forces: list[float]  # accélération longitudinale, traînée comprise, en m/s²
    stretch: float = 1.0  # ralentissement appliqué pour atteindre le temps voulu, piste mouillée surtout

    @property
    def sector_ends_ms(self) -> tuple[int, int]:
        return tuple(round(self.moment_at(share * self.track.length)) for share in SECTORS)  # type: ignore[return-value]

    def moment_at(self, distance: float) -> float:
        place = distance / self.track.length * len(self.speeds)
        index = min(int(place), len(self.speeds) - 1)
        return self.moments[index] + (self.moments[index + 1] - self.moments[index]) * (place - index)

    def distance_at(self, moment: float) -> float:
        """Position au-delà de la ligne comprise : le tour se répète avant le départ et après l'arrivée."""
        laps, rest = divmod(moment, self.moments[-1])
        index = min(bisect_right(self.moments, rest) - 1, len(self.speeds) - 1)
        share = (rest - self.moments[index]) / (self.moments[index + 1] - self.moments[index])
        return (laps * len(self.speeds) + index + share) * self.track.length / len(self.speeds)

    def state(self, moment: float) -> tuple[float, float]:
        """Vitesse (m/s) et accélération totale demandée à la voiture (m/s²)."""
        count = len(self.speeds)
        place = self.distance_at(moment) / self.track.length * count
        index = int(place // 1)
        share = place - index
        a, b = index % count, (index + 1) % count
        return (
            self.speeds[a] + (self.speeds[b] - self.speeds[a]) * share,
            self.forces[a] + (self.forces[b] - self.forces[a]) * share,
        )


def solve(track: Track, style: Style, target_ms: float | None = None) -> Lap:
    count = len(track.xs)
    step = track.length / count
    limit = []
    for index, bend in enumerate(track.curvature):
        grip = style.grip * (style.corners[track.corners[index]] if style.corners else 1.0)
        downforce = 0.0026 * grip
        limit.append(sqrt(1.45 * G * grip / (bend - downforce)) if bend > downforce + 0.0016 else 97.0)
    speeds = limit[:]
    for index in range(2 * count):  # deux tours : la vitesse au départ est celle de l'arrivée
        v = speeds[index % count]
        push = min(1.35 * G, POWER * style.power / max(v, 12)) - DRAG * v * v
        after = (index + 1) % count
        speeds[after] = min(speeds[after], sqrt(max(v * v + 2 * push * step, 4)))
    for index in range(2 * count - 1, -1, -1):
        v = speeds[(index + 1) % count]
        slow = G * style.braking * (1.55 + 0.00052 * v * v)
        speeds[index % count] = min(speeds[index % count], sqrt(v * v + 2 * slow * step))
    moments = [0.0]
    for index in range(count):
        moments.append(moments[-1] + 2000 * step / (speeds[index] + speeds[(index + 1) % count]))
    ratio = (target_ms or moments[-1]) / moments[-1]
    speeds = [v / ratio for v in speeds]
    moments = [at * ratio for at in moments]
    forces = [
        (speeds[(i + 1) % count] ** 2 - speeds[i - 1] ** 2) / (4 * step) + DRAG * speeds[i] ** 2 for i in range(count)
    ]
    return Lap(track, round(moments[-1]), moments, speeds, forces, ratio)


def pedals(speed: float, force: float) -> tuple[int, int]:
    """Accélérateur (0 à 100) et frein (0 ou 100, comme chez le fournisseur réel)."""
    if force < -4.0:
        return 0, 100
    available = min(1.35 * G, POWER / max(speed, 12))
    share = force / available
    if share > 0.86:
        return 100, 0
    return max(0, min(96, round(100 * share))), 0


def measure(lap: Lap, rng: Random, *, late_ms: float = 0, gap: tuple[float, float] | None = None,
            frozen: tuple[float, float] | None = None, bias: tuple[float, float, float] | None = None):
    """Mesures d'un tour, à environ 4 Hz, datées par une horloge décalée. Renvoie (voiture, positions).

    `gap` : intervalle sans mesure. `frozen` : capteur bloqué. `bias` : (début, fin, facteur) sur la vitesse affichée.
    """  # fmt: skip
    car, places = [], []
    moment, held = -1200.0 + rng.uniform(0, 200), None
    while moment < lap.time_ms + 1300:
        speed, force = lap.state(moment)
        # Les pédales se lisent avant ralentissement : un tour lent sous la pluie garde ses phases à pleine charge.
        throttle, brake = pedals(speed * lap.stretch, force * lap.stretch**2)
        kmh = speed * 3.6
        if bias and bias[0] <= moment <= bias[1]:
            kmh *= bias[2]
        gear = sum(kmh >= floor for floor in GEARS)
        low, high = GEARS[gear - 1], GEARS[gear] if gear < 8 else 345
        rpm = round(8900 + 2900 * (kmh - low) / (high - low) + rng.gauss(0, 60))
        row = (round(kmh + rng.gauss(0, 0.6)), rpm, gear, throttle, brake)
        if frozen and frozen[0] <= moment <= frozen[1]:
            row = held = held or row
        if not (gap and gap[0] <= moment <= gap[1]):
            car.append((moment + late_ms, row))
        moment += rng.choice((200, 240, 240, 280)) + rng.uniform(-8, 8)
    moment = -1200.0 + rng.uniform(0, 200)
    while moment < lap.time_ms + 1300:
        x, y = lap.track.at(lap.distance_at(moment))
        if not (gap and gap[0] <= moment <= gap[1]):
            places.append((moment + late_ms, (round(10 * x + rng.gauss(0, 4)), round(10 * y + rng.gauss(0, 4)), 0)))
        moment += rng.choice((180, 220, 220, 260)) + rng.uniform(-8, 8)
    return car, places
