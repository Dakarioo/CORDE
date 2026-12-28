"""Le championnat fictif de CORDE : pilotes, écuries, circuits et forces de chacun. Rien ici ne vient d'un fournisseur.

Les noms, les années (2041 à 2043) et les pays sont inventés pour qu'aucun résultat ne puisse passer pour réel.
"""

from __future__ import annotations

from dataclasses import dataclass

SEED = 20260404
POINTS = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]
SPRINT_POINTS = [8, 7, 6, 5, 4, 3, 2, 1]


@dataclass(frozen=True)
class Driver:
    given: str
    family: str
    code: str
    number: int
    country: str
    born: str
    skill: float  # retard au tour, en %
    noise_ms: float  # dispersion d'un tour à l'autre


DRIVERS = {
    "marchetti": Driver("Élise", "Marchetti", "MAR", 11, "Costanien", "2015-03-14", 0.00, 170),
    "halvorsen": Driver("Tomas", "Halvorsen", "HAL", 27, "Nordmarker", "2012-11-02", 0.06, 150),
    "benkacem": Driver("Idris", "Benkacem", "BEN", 8, "Sarmancien", "2017-06-21", 0.03, 260),
    "sandqvist": Driver("Noa", "Sandqvist", "SAN", 34, "Nordmarker", "2016-01-09", 0.17, 200),
    "quiroga": Driver("Mateo", "Quiroga", "QUI", 5, "Ostrellien", "2011-08-30", 0.10, 180),
    "ashdown": Driver("Wren", "Ashdown", "ASH", 19, "Aldérien", "2014-05-17", 0.21, 230),
    "morisaki": Driver("Kaito", "Morisaki", "MOR", 71, "Tamarin", "2018-02-26", 0.08, 280),
    "ferrand": Driver("Livia", "Ferrand", "FER", 40, "Valdornien", "2013-12-11", 0.24, 190),
    "vogt": Driver("Anselm", "Vogt", "VOG", 66, "Valdornien", "2010-04-05", 0.19, 160),
    "okonjo": Driver("Dara", "Okonjo", "OKO", 52, "Sarmancien", "2016-09-19", 0.14, 240),
    "zelenka": Driver("Pavel", "Zelenka", "ZEL", 15, "Costanien", "2012-07-23", 0.30, 210),
    "verhulst": Driver("Saskia", "Verhulst", "VHL", 23, "Nordmarker", "2015-10-08", 0.22, 250),
    "teixeira": Driver("Rafael", "Teixeira", "TEI", 88, "Ostrellien", "2014-02-13", 0.27, 220),
    "castellan": Driver("Juno", "Castellan", "CAS", 47, "Costanien", "2017-12-28", 0.18, 300),
    "aksoy": Driver("Emre", "Aksoy", "AKS", 31, "Tamarin", "2013-03-31", 0.33, 230),
    "grantham": Driver("Hollis", "Grantham", "GRA", 62, "Aldérien", "2011-06-06", 0.36, 200),
    "novakova": Driver("Mila", "Novakova", "NOV", 93, "Valdornien", "2020-01-22", 0.20, 310),
}
TEAMS = {
    "ardent": ("Ardent", "Costanien"),
    "boree": ("Borée", "Nordmarker"),
    "cobalt": ("Cobalt Course", "Aldérien"),
    "equinoxe": ("Équinoxe", "Valdornien"),
    "halcyon": ("Halcyon", "Sarmancien"),
    "ionique": ("Ionique", "Ostrellien"),
    "meridien": ("Méridien", "Valdornien"),
    "orage": ("Orage", "Tamarin"),
}
# Retard au tour de chaque voiture, en %, saison par saison.
CARS = {
    2041: {"ardent": 0.00, "meridien": 0.24, "halcyon": 0.40, "boree": 0.52, "cobalt": 0.86, "equinoxe": 0.98,
           "ionique": 1.30, "orage": 1.52},
    2042: {"meridien": 0.00, "ardent": 0.12, "halcyon": 0.22, "cobalt": 0.55, "boree": 0.70, "equinoxe": 0.92,
           "orage": 1.10, "ionique": 1.28},
    2043: {"halcyon": 0.00, "ardent": 0.05, "meridien": 0.16, "cobalt": 0.34, "equinoxe": 0.62, "boree": 0.80,
           "ionique": 0.95, "orage": 1.05},
}  # fmt: skip
LINE_UPS = {
    2041: {"ardent": ("marchetti", "quiroga"), "meridien": ("halvorsen", "ferrand"), "halcyon": ("benkacem", "ashdown"),
           "boree": ("sandqvist", "vogt"), "cobalt": ("okonjo", "teixeira"), "equinoxe": ("morisaki", "zelenka"),
           "ionique": ("verhulst", "aksoy"), "orage": ("castellan", "grantham")},
    2042: {"ardent": ("marchetti", "quiroga"), "meridien": ("halvorsen", "morisaki"), "halcyon": ("benkacem", "ashdown"),
           "boree": ("sandqvist", "vogt"), "cobalt": ("okonjo", "ferrand"), "equinoxe": ("zelenka", "teixeira"),
           "ionique": ("verhulst", "aksoy"), "orage": ("castellan", "grantham")},
    2043: {"ardent": ("marchetti", "okonjo"), "meridien": ("halvorsen", "morisaki"), "halcyon": ("benkacem", "sandqvist"),
           "boree": ("ashdown", "vogt"), "cobalt": ("quiroga", "ferrand"), "equinoxe": ("novakova", "teixeira"),
           "ionique": ("verhulst", "castellan"), "orage": ("aksoy", "zelenka")},
}  # fmt: skip
# Remplacement en cours de saison : (saison, écurie, sortant, entrant, à partir de la manche).
SWAP = (2042, "orage", "grantham", "novakova", 4)


@dataclass(frozen=True)
class Circuit:
    name: str
    locality: str
    country: str
    event: str
    place: tuple[float, float]
    length_m: float
    laps: int
    # Sommets du tracé et rayon du virage, en mètres : lignes droites et arcs de cercle.
    corners: tuple[tuple[float, float, float], ...]
    pit_loss_ms: int
    wear: float  # perte par tour, relative à un circuit moyen


CIRCUITS = {
    # Tracé dessiné pour l'étude Ligne Pure (« Un tour à la loupe »).
    "nerval": Circuit("Circuit des Falaises", "Nerval", "Costane", "Grand Prix de Nerval", (-41.2, -108.4), 5000, 34,
        ((322, 154, 62), (320, 115, 48), (249, 110, 95), (199, -2, 34), (132, 77, 88), (68, 32, 120), (3, 78, 30),
         (74, 114, 105), (94, 154, 85)), 21_500, 1.0),
    "orsenne": Circuit("Anneau d'Orsenne", "Orsenne", "Valdorne", "Grand Prix d'Orsenne", (-38.6, -112.9), 5820, 29,
        ((0, 0, 110), (150, -6, 160), (205, 48, 42), (168, 74, 95), (182, 122, 70), (112, 108, 210), (66, 146, 130),
         (-24, 132, 60), (-8, 78, 150), (-58, 44, 90)), 20_100, 1.2),
    "lumiere": Circuit("Circuit urbain de Port-Lumière", "Port-Lumière", "Sarmance", "Grand Prix de Port-Lumière",
        (-35.1, -104.7), 3900, 42,
        ((0, 0, 22), (96, 4, 18), (92, 38, 26), (138, 44, 40), (132, 86, 16), (88, 82, 20), (84, 58, 24), (46, 62, 30),
         (50, 98, 19), (-14, 94, 34), (-8, 46, 21), (18, 44, 24), (14, 22, 28)), 19_300, 0.7),
    "valombre": Circuit("Autodrome de Valombre", "Valombre", "Valdorne", "Grand Prix de Valombre", (-39.9, -110.2),
        4710, 35,
        ((0, 0, 45), (128, -8, 24), (140, 28, 60), (94, 46, 38), (114, 82, 90), (68, 104, 52), (44, 60, 70),
         (14, 92, 34), (-34, 72, 58), (-10, 34, 80), (-46, 12, 40)), 22_400, 1.1),
    "kestrel": Circuit("Kestrel Park", "Kestrel", "Aldérie", "Grand Prix d'Aldérie", (-44.3, -99.5), 5340, 31,
        ((0, 0, 140), (84, -26, 120), (158, 8, 55), (128, 50, 75), (170, 92, 38), (118, 124, 110), (82, 80, 64),
         (40, 116, 85), (-16, 92, 48), (12, 52, 90), (-34, 30, 66)), 20_800, 1.3),
    "tamarine": Circuit("Circuit des Sables", "Tamarine", "Ostrelle", "Grand Prix des Sables", (-29.4, -101.8), 5180, 32,
        ((0, 0, 60), (172, 2, 20), (178, 36, 45), (122, 48, 30), (152, 86, 85), (98, 116, 40), (60, 72, 55),
         (20, 108, 28), (-36, 84, 70), (4, 44, 50), (-32, 18, 36)), 22_900, 1.5),
    "brumes": Circuit("Circuit des Brumes", "Haute-Brume", "Nordmark", "Grand Prix de Nordmark", (-51.7, -115.6), 5600, 30,
        ((0, 0, 58), (42, -30, 95), (186, -34, 26), (204, 12, 50), (152, 30, 72), (172, 76, 44), (112, 92, 120),
         (80, 46, 34), (34, 82, 76), (-22, 62, 48)), 21_200, 0.9),
}  # fmt: skip


@dataclass(frozen=True)
class Race:
    circuit: str
    day: str  # MMJJ
    sprint: bool = False
    wet: bool = False
    safety_car: tuple[int, int] | None = None
    virtual: tuple[int, int] | None = None
    has_qualifying: bool = True
    is_run: bool = True


CALENDAR = {
    2041: [
        Race("nerval", "0317"), Race("lumiere", "0414", safety_car=(18, 21)),
        Race("orsenne", "0519", has_qualifying=False), Race("kestrel", "0707", sprint=True),
        Race("tamarine", "0922", virtual=(12, 13)),
    ],
    2042: [
        Race("nerval", "0316"), Race("valombre", "0413", safety_car=(9, 12)), Race("lumiere", "0525"),
        Race("kestrel", "0706", sprint=True), Race("brumes", "0831", wet=True), Race("tamarine", "1012"),
    ],
    2043: [
        Race("nerval", "0315"), Race("orsenne", "0419", virtual=(16, 17)), Race("valombre", "0524"),
        Race("lumiere", "0628", safety_car=(23, 26)), Race("kestrel", "0802", sprint=True),
        Race("brumes", "0906", wet=True), Race("tamarine", "1018", is_run=False), Race("orsenne", "1122", is_run=False),
    ],
}  # fmt: skip
