"""Moteur d'analyse, au-dessus de Gold.

    with PerformanceEngine.open(Settings.load()) as performance:
        performance.compare_drivers(2026, "ANT", "RUS")

Partout, un écart se lit « B moins A » : positif, B est plus lent ou moins bien classé. Aucune méthode n'affiche ni ne
conclut : elles rendent une `Analysis` complète.
"""

from corde.performance.drivers import DriverAnalyses
from corde.performance.laps import LapAnalyses
from corde.performance.race import RaceAnalyses
from corde.performance.seasons import SeasonAnalyses


class PerformanceEngine(DriverAnalyses, LapAnalyses, RaceAnalyses, SeasonAnalyses):
    """Réunit toutes les analyses derrière une seule connexion à Gold."""
