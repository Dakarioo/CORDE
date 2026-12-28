# Comparer deux tours

`compare_laps` rapproche deux tours d'une même séance : deux pilotes, ou deux tours du même pilote. Les temps et les secteurs sont chronométrés. Tout ce qui se passe entre deux lignes de chronométrage est estimé, et l'analyse dit avec quelle incertitude.

## Ce que donne la source

| Donnée d'OpenF1 | Fréquence ou précision | Conséquence |
| --- | --- | --- |
| Vitesse, régime, rapport, accélérateur, frein | Environ 4 mesures par seconde | Un geste plus court qu'un quart de seconde peut manquer |
| Frein | Tout ou rien | Aucune intensité de freinage |
| Coordonnées de la voiture | Environ 4 mesures par seconde, unité non documentée | Décimètre déduit de la longueur des tracés |
| Distance parcourue | Absente | À reconstruire |
| Départ du tour | Approximatif, à 0,1 s près le plus souvent, parfois 1 s | Horloge à vérifier avant toute comparaison |
| Temps du tour et secteurs | Au millième | Seuls repères exacts |

## Méthode d'alignement

1. **Mesures figées.** Trois mesures de suite identiques sur les cinq canaux, moteur tournant, n'en font qu'une. Le reste devient un trou.
2. **Horloge.** Toutes les voitures passent les mêmes lignes à des instants chronométrés. Le décalage qui ramène leurs coordonnées au même endroit est retiré. Il faut au moins trois tours échantillonnés dans la séance.
3. **Distance.** La vitesse est intégrée. Dans un trou de plus de 1 500 ms, la distance vient des coordonnées.
4. **Repères.** Les fins de secteur et l'arrivée sont placées au même endroit pour les deux tours. L'écart y est donc exact.
5. **Grille commune.** 300 positions par défaut. La vitesse s'interpole en ligne droite ; accélérateur, frein et rapport gardent leur dernière valeur mesurée.
6. **Trous.** Aucun écart n'est calculé dans un trou. L'analyse compte les positions concernées.

L'écart progressif est la différence de temps au même endroit du circuit, B moins A. Soustraire deux vitesses ne donnerait pas un écart de temps.

## Méthodes comparées

`scripts/measure_alignment.py` demande à chaque méthode de deviner l'instant où la voiture passe une fin de secteur, sans lui donner ce chronométrage. L'erreur est la différence avec l'instant mesuré, sur 92 séances de qualifications et 827 paires de tours.

| Méthode | Erreur médiane | Neuvième décile | Maximum |
| --- | ---: | ---: | ---: |
| Même part du temps du tour | 75 ms | 224 ms | 1 327 ms |
| Même distance en mètres | 48 ms | 149 ms | 2 219 ms |
| Même part de la distance | 30 ms | 88 ms | 670 ms |
| Distance calée sur les autres repères | 25 ms | 77 ms | 911 ms |
| Distance calée, horloges corrigées (méthode retenue) | 25 ms | 72 ms | 914 ms |
| Coordonnées seules | 64 ms | 173 ms | 1 394 ms |
| Coordonnées seules, horloges corrigées | 46 ms | 124 ms | 230 ms |
| Méthode retenue, tours à secteur incohérent écartés | 25 ms | 71 ms | 258 ms |

Le calage sur les secteurs divise par trois l'erreur d'une comparaison à même part du temps. La correction des horloges enlève encore quelques millisecondes au neuvième décile. Les coordonnées seules se trompent davantage en général, mais jamais de beaucoup une fois les horloges corrigées. C'est pourquoi elles servent de contrôle et de secours dans les trous, pas de méthode principale. 18 comparaisons sur 1 654 ont été refusées, faute de mesures sur tout le tour.

### Tours dont la distance est fausse

L'erreur maximale venait de quelques tours seulement. Le contrôle ajouté compare la longueur estimée de chaque secteur à la médiane des tours du même Grand Prix : le circuit est le même pour tous.

| Tour signalé | Secteur | Écart de longueur | Cause |
| --- | ---: | ---: | --- |
| Albon, Silverstone 2024, tour 22 | 2 | −7,5 % | Vitesse et coordonnées figées ensemble |
| Bortoleto, Suzuka 2026, tour 13 | 3 | −4,7 % | Vitesse figée 22 s, coordonnées irrégulières pendant ce trou |
| Verstappen, Shanghai 2026, tour 19 | 2 | +3,2 % | Plusieurs gels courts, sous le seuil d'un trou |

Ces trois secteurs sont les seuls sur 2 760 à dépasser 2 %. Les écarter retire quatre comparaisons sur 1 636 et ramène l'erreur maximale de la méthode retenue de 914 à 258 ms. Pour eux, `compare_laps` garde l'écart mais ne le juge plus face à l'incertitude, et l'écrit dans ses avertissements. Le fichier publié porte `is_distance_consistent` à faux.

La méthode retenue connaît en service une ligne de plus que dans ce test. L'erreur réelle entre deux repères est donc plutôt plus faible que celle du tableau.

## Incertitude

Deux contrôles sont calculés pour chaque séance et publiés avec elle.

| Contrôle | Principe | Médiane des séances |
| --- | --- | ---: |
| Repère retiré | Erreur à une fin de secteur quand on la retire du calage, neuvième décile | 51 ms |
| Coordonnées seules | Désaccord avec un écart calculé sans vitesse ni intégration, neuvième décile | 141 ms |

L'erreur d'alignement est une erreur de position. Elle vaut à peu près autant de mètres partout, mais pas autant de temps.

| Vitesse de la voiture la plus lente | Désaccord, neuvième décile | Soit en temps |
| --- | ---: | ---: |
| Moins de 100 km/h | 7,2 m | 300 ms |
| 100 à 150 km/h | 7,2 m | 212 ms |
| 150 à 200 km/h | 8,0 m | 165 ms |
| 200 à 250 km/h | 8,7 m | 138 ms |
| 250 à 300 km/h | 9,6 m | 125 ms |
| 300 km/h et plus | 11,1 m | 125 ms |

L'incertitude est donc calculée à l'endroit étudié : `coordinate_gap_p90_m` divisé par la vitesse locale. Un écart qui gonfle dans une épingle puis disparaît à la sortie reste sous cette limite. Il ne doit pas être commenté.

## Exemple mesuré

Qualifications d'Abu Dhabi 2026, tour 19 d'Antonelli (1:24.073) et tour 16 de Russell (1:24.160).

| Grandeur | Valeur | Nature |
| --- | ---: | --- |
| Écart au tour | +87 ms pour Russell | Chronométré |
| Secteurs 1, 2 et 3 | −2, −1 et +90 ms | Chronométrés |
| Plus grande avance de Russell | −50 ms à 48 % du tour, incertitude 118 ms | Estimée, non établie |
| Plus grand retard de Russell | +293 ms à 83 % du tour, incertitude 321 ms | Estimé, non établi |
| Horloges corrigées | −102 et −60 ms | Estimées |
| Positions sans écart | 7 sur 300 | Trou de mesure |

Le secteur 3 fait la différence entre les deux tours, le chronométrage le montre. L'endroit exact dans ce secteur n'est pas établi.

Un tour de course se compare de la même façon. Au tour 40, chargé à la demande au prix de quatre requêtes, Russell est plus rapide de 395 ms : +35, −253 et −177 ms par secteur.

## Profils de conduite

| Champ | Lecture |
| --- | --- |
| `full_throttle_pct`, `partial_throttle_pct`, `coasting_pct`, `braking_pct` | Parts du temps du tour |
| `throttle_brake_overlap_pct` | Accélérateur et frein actionnés ensemble |
| `full_throttle_releases` | Nombre de fois où la pleine charge est relâchée |
| `gear_changes`, `max_rpm`, `distribution` | Rapports, régime, temps passé par rapport et par tranche de vitesse |
| `braking_zones` | Début, durée, vitesse d'entrée et vitesse minimale de chaque freinage |

Les seuils se règlent dans `[driving]` : pleine charge à partir de 99 %, accélérateur fermé jusqu'à 1 %, deux appuis réunis s'ils sont séparés de moins de 300 ms.

| Tour de qualifications à Abu Dhabi 2026 | Antonelli | Russell |
| --- | ---: | ---: |
| Pleine charge | 60,4 % | 62,8 % |
| Charge partielle | 26,8 % | 19,0 % |
| Freinage | 16,8 % | 17,0 % |
| Changements de rapport | 46 | 47 |
| Vitesse de pointe | 328 km/h | 328 km/h |

Ces chiffres décrivent des mesures. Ils n'expliquent ni l'intention du pilote, ni ses réglages, ni la gestion de l'énergie.

Le début d'un freinage est donné par deux positions : la dernière mesure sans frein et la première avec frein. Entre les deux, il s'écoule en général de 240 à 400 ms, soit une vingtaine de mètres ou plus à 300 km/h. Aucun point de freinage exact n'est annoncé.

## Tours refusés ou signalés

| Cas | Traitement |
| --- | --- |
| Mesures qui ne couvrent pas tout le tour | Pas d'écart progressif ; secteurs seuls. C'est le cas du tour de pole de Suzuka 2026, figé pendant 26,6 s |
| Capteur muet (Russell, Miami 2025, tour 19) | Pas d'écart progressif ; alerte de qualité |
| Secteur estimé à plus de 2 % de la médiane | Écart donné, jamais présenté comme établi ; avertissement et alerte de qualité |
| Moins de trois tours échantillonnés | Horloge non vérifiée, avertissement |
| Secteurs absents | Tours non recalés, avertissement |
| Gommes différentes, temps annulé, drapeau autre que vert | Comparaison donnée, avertissement |

## Limites

- Une erreur d'horloge commune à tous les tours d'une séance reste invisible. Elle ne change pas l'écart entre deux tours.
- Les coordonnées de Shanghai 2026 et de Las Vegas 2024 sont moins fidèles : l'incertitude y atteint environ 18 m, contre 9 m en médiane.
- La moyenne de l'écart par la vitesse et de l'écart par les coordonnées réduit les plus grosses erreurs. Cette piste n'a pas été retenue sans une étude plus longue.
- Le règlement de 2026 change la gestion de l'énergie. La part de pleine charge et la vitesse de pointe ne se comparent pas aux saisons précédentes.
