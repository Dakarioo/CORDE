# Phase 03 : bilan

## En bref

Le moteur sait maintenant comparer, et dire ce que vaut chaque comparaison. Il confronte deux pilotes, deux tours, des rythmes de course, des stratégies et des saisons. Chaque réponse porte ses unités, sa méthode, ses exclusions, ses avertissements et ses sources.

| | Phase 02 | Phase 03 |
| --- | ---: | ---: |
| Grands Prix chargés en détail | 7 | 93 sur 93 |
| Grands Prix publiés en local | 6 | 91 |
| Analyses disponibles | Duel de coéquipiers par course | 11 |
| Indicateurs définis | 19 | 35 |
| Tests | 241 | 374 |

Aucune donnée n'est en ligne. Aucune interface n'a été développée.

**Verdict : phase validée.** Les 93 courses disputées depuis 2023 sont chargées en détail et 91 passent tous les contrôles bloquants. Les analyses résistent à un second calcul indépendant, 184 recoupements sur 184, et les temps au tour à une seconde source, 101 594 identiques sur 101 598. Trois réserves demeurent. Entre deux lignes de chronométrage, l'écart de télémétrie reste une estimation. Deux Grands Prix sont refusés à cause de leur source. Et rien ne peut être mis en ligne avant une réponse des fournisseurs sur les droits.

## Ce qui a été livré

| Axe | Livraison | Détail |
| --- | --- | --- |
| Historique | Collecte par lot, une seule reconstruction, suivi du reste à charger | [02](02_HISTORICAL_COVERAGE.md) |
| Télémétrie | Deux tours quelconques, écart progressif, incertitude locale, profils de conduite | [03](03_TELEMETRY_INTELLIGENCE.md) |
| Rythme et stratégies | Rythme relatif au peloton, relais, gommes, arrivée attendue depuis la grille | [04](04_RACE_PACE_AND_STRATEGY.md) |
| Pilotes et écuries | Duels appariés par Grand Prix, coéquipiers, plusieurs saisons | [05](05_DRIVER_COMPARISON.md) |
| Statistiques | Médianes, intervalles par groupes, test des signes, pente robuste | [06](06_STATISTICAL_METHODS.md) |
| Performance Engine et exports | 11 analyses, 7 types de fichiers nouveaux, contrat 1.2.0 | [07](07_ANALYTICS_CONTRACTS.md) |
| Validation | Tests, démonstrations, confrontation aux sources | [08](08_VALIDATION_RESULTS.md) |

L'état de départ est décrit dans [01_PHASE_03_AUDIT.md](01_PHASE_03_AUDIT.md).

## Résultats observés

Quatre exemples, tous reproductibles avec `scripts/demonstrate_performance.py`.

| Question | Réponse |
| --- | --- |
| Antonelli et Russell en 2026 | Antonelli plus rapide en course de 0,27 % au même tour, intervalle de 0,11 à 0,56 % ; aucun écart établi en qualifications (13 duels à 10) |
| Leurs meilleurs tours à Abu Dhabi | Antonelli devant de 87 ms, écart fait dans le secteur 3 ; l'endroit exact n'est pas établi |
| Rythme de course à Abu Dhabi | Verstappen premier, 1,20 % sous la médiane du peloton ; les quatre premiers rythmes tiennent en 0,15 point |
| Russell de 2023 à 2026 | Écart médian au meilleur temps des qualifications de 0,72 % en 2023 à 0,24 % en 2026 ; aucune étape annuelle n'est établie à elle seule |

Ces écarts décrivent des résultats. Ils ne séparent pas le pilote de sa voiture.

## Sources

| Source | Apport | Licence |
| --- | --- | --- |
| Jolpica | Calendrier, résultats, qualifications, classements, temps au tour de contrôle | CC BY-NC-SA 4.0 |
| OpenF1 | Tours, secteurs, relais, arrêts, messages, météo, télémétrie | CC BY-NC-SA 4.0 |

Aucune source n'a été ajoutée. OpenF1 ne couvre pas les saisons antérieures à 2023.

## Performances

| Traitement | Volume | Durée |
| --- | --- | ---: |
| Données normalisées refaites depuis les réponses brutes | 93 Grands Prix, aucune requête | 32 s |
| Reconstruction de la base d'analyse | 61,6 Mo | 30 à 37 s |
| Recalcul complet : base, contrôles, publication | 2 048 fichiers | 2 min 43 s |
| Reprise d'une saison déjà collectée | 17 à 24 Grands Prix | 1 min 17 s à 1 min 42 s |
| Une analyse | | 0,02 à 0,19 s |
| Suite de tests | 374 tests | 70 s |

La publication locale pèse 34,8 Mo, dont 8,6 Mo compressés. Un Grand Prix représente 22 fichiers et 93 ko compressés en médiane. GitHub Pages admet 1 Go.

Mesures prises sur le poste de travail, dont le processeur était partagé avec d'autres calculs.

## Tests

374 tests hors réseau réussissent, contre 241 au départ, tous conservés. Ils parcourent 99 % des 4 818 instructions. Deux tests supplémentaires interrogent les vraies API.

## Problèmes rencontrés

La reprise d'historique a servi de banc d'essai : chaque saison a apporté des cas absents de 2026.

1. **Données qui mentent sans erreur.** OpenF1 fige parfois la vitesse, décale l'horloge d'un tour ou perd des tours entiers. Le moteur détecte ces trois cas.
2. **Statuts incohérents.** Jolpica laisse un rang ou un nombre de tours nul à certains disqualifiés. Le statut prime désormais.
3. **Incertitude mal placée.** Une incertitude moyenne sur le tour faisait passer pour réels des écarts de virage lent. Elle dépend maintenant de l'endroit.
4. **Absence lue comme un zéro.** OpenF1 ne donne aucun arrêt aux stands pour les six premières courses de 2023. Le moteur y lisait « 0 arrêt » ; il reprend maintenant ceux de Jolpica et le signale.
5. **Quota.** Jolpica limite la reprise à environ 25 Grands Prix par heure.

La liste complète figure dans les rapports [01](01_PHASE_03_AUDIT.md), [02](02_HISTORICAL_COVERAGE.md) et [08](08_VALIDATION_RESULTS.md).

## Limites

- Entre deux fins de secteur, l'écart progressif est estimé. Son incertitude vaut environ 9 m, soit 110 ms à 300 km/h et 330 ms à 100 km/h.
- Trafic, carburant, réglages et consignes sont inconnus. Aucune analyse n'attribue de cause.
- Un intervalle calculé dans une seule course reste un peu étroit : 95 % annoncés valent plutôt 90 %.
- La télémétrie se limite au meilleur tour des dix premiers des qualifications, sauf demande.
- Miami 2025 et Las Vegas 2024 ne sont pas publiés. Les qualifications de Bakou 2025 manquent chez OpenF1.
- Les six premières courses de 2023 n'ont pas de durée d'immobilisation aux stands.

## GitHub Actions

| Élément | État |
| --- | --- |
| Vérification du code | Réussie à chaque envoi de la phase |
| Traitement ciblé, machine neuve | [Réussi](https://github.com/Dakarioo/CORDE/actions/runs/52308143965) en 5 min 17 s, 122 requêtes |
| Traitement ciblé, cache repris | [Réussi](https://github.com/Dakarioo/CORDE/actions/runs/52309289827) en 46 s, aucune requête, publication inchangée |
| Actualisations programmées | Jamais exécutées ; la variable `CORDE_SCHEDULE` n'existe pas |
| Release et Pages | Jamais exécutées ; bloquées par les droits |

Les artefacts ont été téléchargés et relus. Ils ne contiennent ni temps au tour, ni télémétrie. Détail dans [GITHUB_ACTIONS_STRATEGY.md](../GITHUB_ACTIONS_STRATEGY.md).

## Risques de publication

| Risque | Situation |
| --- | --- |
| Mise en ligne d'un jeu dérivé sans autorisation claire | Bloquée dans la configuration, le moteur et les workflows |
| Cache d'Actions lisible par un workflow externe approuvé | Risque accepté tant que le propriétaire relit les propositions avant de les approuver |
| Valeurs isolées dans les journaux publics | Quelques exemples d'alerte, sans jeu de données |
| Usage commercial | Exclu par les deux licences |

Le code peut rester public. Les données attendent une réponse des fournisseurs.

## Recommandations pour la phase 04

1. Écrire à OpenF1 et à Jolpica pour confirmer la mise en ligne de fichiers dérivés, non commerciale et attribuée. C'est la seule étape qui bloque un site public.
2. Construire l'interface sur les fichiers existants. Commencer par `performance.json`, `pace.json` et `telemetry/index.json`, déjà suffisants pour un duel, une course et un tour.
3. Afficher l'incertitude. Une courbe d'écart sans sa marge d'erreur dirait plus que les données.
4. Activer les actualisations programmées avec `CORDE_SCHEDULE`, après une semaine d'exécutions manuelles sans surprise.
5. Étudier la moyenne des deux méthodes d'alignement, qui réduit les plus grosses erreurs dans les premiers essais.
6. Servir un petit fichier de version. Le manifeste pèse 130 ko compressés avec 91 Grands Prix. Il doit rester un outil de contrôle, pas le premier fichier chargé par une page.
7. Ajouter les essais libres seulement si une analyse en a besoin.

## Commits

| Empreinte | Contenu |
| --- | --- |
| `b70d426` | Performance Engine, analyses et exports de comparaison |
| `0dda485` | Données des fournisseurs tenues hors des Releases, pages et artefacts |
| `df7902e` | Mesures de télémétrie figées traitées comme un trou |
| `09e0bb6` | Intervalles élargis pour les petits échantillons, pente robuste des relais |
| `a85c0d9` | Relais attribués à des voitures absentes mis de côté |
| `b0c4381` | Meilleur tour en course sans premier tour ni passage aux stands |
| `2eca8c0` | Écart progressif jugé face à l'incertitude de l'endroit |
| `eb495f3` | Disqualifiés annoncés sans nombre de tours |
| `529f9c0` | Disqualification prioritaire sur le rang |
| `be6d9f6` | Courses aux tours non confirmés exclues des comparaisons |
| `8ea8fd3` | Temps dans la voie des stands comparés à la précision de la source |
| `c9b3467` | Tours à la distance estimée fausse signalés |
| `4b9e442` | Tours terminés sans temps, points absents d'OpenF1 |
| `bcd77fe` | Forfaits annoncés avant la course |
| `405bb8e` | Arrêts repris de Jolpica, horaire de Melbourne 2023 |

Tous portent la seule identité Git du propriétaire et sont sur `origin/main`. Le commit qui ajoute ce tableau ne peut pas citer sa propre empreinte.
