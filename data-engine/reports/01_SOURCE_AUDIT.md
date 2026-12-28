# Audit des sources

Relevé du 28 décembre 2026. Une affirmation est marquée « testé » si une requête réelle l'a confirmée ce jour-là, « documenté » si elle vient seulement du fournisseur.

## Décision

| Source | Rôle dans CORDE | État |
| --- | --- | --- |
| Jolpica | Calendrier, identités, résultats, classements ; contrôle des tours et des arrêts | Connecteur en service |
| OpenF1 | Tours et secteurs, relais, arrêts, météo, direction de course, télémétrie ; contrôle des résultats | Connecteur en service |
| FastF1 | Aucun pour l'instant | Tours et télémétrie inaccessibles sans abonnement |
| F1DB | Secours et arbitre possible pour l'historique | Testé, non intégré |

Aucune de ces sources n'est officielle. Toutes dépendent, directement ou non, des données de chronométrage de la Formule 1.

## Comparaison

| Critère | Jolpica | OpenF1 | FastF1 3.10.0 | F1DB v2026.23.0 |
| --- | --- | --- | --- | --- |
| Couverture | 1950 à 2026 (testé) | 2023 à 2026 (testé) | Séances depuis 2018 (documenté) | 1950 à 2026 (testé) |
| Granularité | Résultat, tour, arrêt | Tour, secteur, échantillon à environ 4 Hz | Tour, secteur, échantillon | Résultat, arrêt |
| Accès | Libre | Libre pour l'historique | Bibliothèque Python ; F1TV Access pour l'essentiel | Fichiers à télécharger |
| Coût | Gratuit, offre de soutien | Gratuit ; 9,90 € par mois pour le direct | Gratuit, plus l'abonnement F1TV | Gratuit |
| Quota annoncé | 4 requêtes/s, 500/h | 3 requêtes/s, 30/min | Sans objet | Sans objet |
| Licence | CC BY-NC-SA 4.0 | CC BY-NC-SA 4.0 | MIT pour le code | CC BY 4.0 |
| Format | JSON | JSON, CSV | Objets pandas | CSV, JSON, SQL |
| Pagination | `limit` et `offset`, 100 lignes au plus | Aucune ; filtres | Sans objet | Sans objet |
| Fraîcheur | Délai non documenté | Délai non documenté hors offre payante | 30 à 120 minutes après la séance (documenté) | Après chaque Grand Prix (documenté) |

## Jolpica

L'API reprend le format d'Ergast. Elle a répondu pour les 77 saisons, 78 circuits et 886 pilotes annoncés.

La profondeur dépend de la donnée. Les premières manches testées situent le début de chaque série.

| Donnée | Absente | Présente |
| --- | --- | --- |
| Résultats de course | | 1950 |
| Qualifications | 1993 | 1994 |
| Temps au tour | 1995 | 1996 |
| Arrêts aux stands | 2010 | 2011 |

Pour Abu Dhabi 2026, l'API renvoie 22 résultats, 22 lignes de qualifications, 1 154 tours et 36 arrêts.

Pièges constatés :

- `limit=200` est ramené à 100 sans erreur. Le moteur se fie au total annoncé, jamais au nombre demandé.
- Une manche inexistante renvoie un code 200 avec un total de zéro.
- L'heure d'un arrêt est locale et sans fuseau.
- Depuis 2025, le motif d'un abandon se réduit à « Retired ».
- Le numéro de manche a changé en 2026 après deux annulations. Il ne peut pas servir de clé.

Conditions d'utilisation, mises à jour le 5 décembre 2026 : usage non commercial, attribution, partage à l'identique, aucune garantie. Le quota sans authentification doit baisser et des jetons sont prévus. Un User-Agent propre au client est exigé. Une copie complète de la base, différée de 14 jours, est téléchargeable (testé : 14,97 Mo).

## OpenF1

### Endpoints testés

| Endpoint | Lignes | Observation |
| --- | --- | --- |
| `sessions` | 131 en 2026 | 27 week-ends : 23 courses, 2 essais, 2 annulations |
| `meetings` | 27 en 2026 | Nom et circuit du week-end ; `sessions` suffit au moteur |
| `drivers` | 22 | Numéro valable pour la séance seulement |
| `laps` | 1 157 en course, 305 en qualifications | Départ du tour approximatif (documenté) |
| `stints` | 58 en course | Gomme et âge du train |
| `pit` | 36 | Voie des stands et immobilisation |
| `weather` | 151 en course | Environ un relevé par minute |
| `race_control` | 163 en course | Texte libre |
| `session_result` | 22 | Sert de contrôle |
| `car_data` | 18 084 pour un pilote | 3,1 Mo pour une séance de qualifications |
| `location` | 18 660 pour un pilote | 2,4 Mo ; unité non documentée |
| `intervals` | 26 151 en course | 3,7 Mo ; non chargé |

Les comptages portent sur Abu Dhabi 2026 (séances 11432 et 11436), sauf `sessions`. `position` (605 lignes), `overtakes` (309), `starting_grid` (22 en qualifications, vide en course) et `team_radio` (16) répondent aussi et ne sont pas chargés.

### Pièges constatés

- Une recherche vide et un endpoint inexistant renvoient la même erreur 404 « No results found. ». Le connecteur n'accepte donc qu'une liste fermée d'endpoints.
- Aucune donnée en 2022, 118 séances en 2023.
- `car_data` sans numéro de voiture renvoie une erreur 422. Il faut filtrer par pilote et par fenêtre de temps.
- La télémétrie commence environ 2 h 24 avant la séance. À l'arrêt, l'accélérateur et le frein valent 104, hors de leur domaine de 0 à 100.
- 3 746 positions sur 18 660 valent (0, 0).
- `drs` est vide partout en 2026.
- Au premier tour de course, OpenF1 mesure 236 à 533 ms de plus que Jolpica selon le Grand Prix.
- Au Qatar 2026, huit pilotes ont deux tours réunis sur une ligne. Le défaut et sa réparation sont décrits dans [04_DATA_QUALITY.md](04_DATA_QUALITY.md).

### Conditions

L'offre gratuite est décrite ainsi : « Historical data | Personal use ». Le direct et des quotas doublés demandent l'offre payante et un jeton OAuth2 d'une heure. Le dépôt porte la licence CC BY-NC-SA 4.0. Aucune page de conditions n'a été trouvée : `/terms`, `/pricing` et `/faq` renvoient 404. La compatibilité entre « Personal use » et un site public reste donc à faire confirmer par OpenF1.

La documentation annonce aussi le retrait de `country_code` et `pit_duration` après la saison 2026. Le moteur n'utilise ni l'un ni l'autre.

## FastF1

La version 3.10.0 a été installée dans un environnement séparé et testée sans compte.

| Appel | Résultat |
| --- | --- |
| `get_event_schedule(2026)` | Réussi, 25 lignes |
| `Ergast().get_race_results(2026, 23)` | Réussi, 22 lignes |
| `session.results` | Réussi, 22 lignes |
| `session.laps` | Échec : `DataNotLoadedError` |
| `session.car_data` | Vide |

Depuis la version 3.9.0 (24 octobre 2026), la plupart des fonctions demandent un abonnement F1TV Access. Les appels réussis portent sur des données que Jolpica fournit déjà. Aucun contournement n'a été tenté et aucun connecteur n'a été écrit. FastF1 retrouverait un intérêt pour les saisons 2018 à 2022, absentes d'OpenF1, si un abonnement était pris et si ses conditions autorisaient cet usage.

## F1DB

L'archive CSV (4,5 Mo) a été téléchargée et son empreinte SHA-256 vérifiée. Pour Abu Dhabi 2026, elle contient 22 résultats, 22 qualifications et 36 arrêts. Le temps du vainqueur est identique à celui de Jolpica : 5 256 635 ms. Elle donne aussi la longueur du circuit, 5,281 km, qu'aucune des deux API ne fournit.

F1DB n'a ni tours ni télémétrie, et son format doit changer avec la version 2027. Sa licence est la plus souple du lot. C'est le meilleur candidat pour remplacer Jolpica sur l'historique en cas d'arrêt du service.

## Fiabilité des identifiants

| Identifiant | Stabilité | Usage retenu |
| --- | --- | --- |
| Clé pilote Jolpica (`antonelli`) | Stable d'une saison à l'autre sur 2023 à 2026 | Base de l'identifiant interne |
| Numéro de voiture | Change : le n° 1 était Verstappen en 2025, Norris en 2026 | Rapprochement dans une séance, confirmé par le code à trois lettres |
| Numéro de manche | Change après une annulation | Attribut |
| Nom du Grand Prix | Trompeur : le Grand Prix de Bahreïn 2026 s'est couru à Sepang | Affichage |
| `session_key`, `meeting_key` | Propres à OpenF1 | Table de correspondance |

## Risques

| Risque | Conséquence | Parade en place |
| --- | --- | --- |
| Arrêt ou quota réduit de Jolpica | Plus de nouveaux résultats | Bronze conservé ; F1DB identifié comme secours |
| Fermeture de l'accès gratuit d'OpenF1 | Plus de tours détaillés ni de télémétrie | Bronze conservé ; aucun remplaçant gratuit trouvé |
| Changement de format | Données fausses sans alerte | Contrats stricts à la lecture, arrêt avant publication |
| Usage commercial futur | Contraire aux licences | À négocier avant toute publicité, vente ou abonnement |
| Droits sur les données d'origine | Incertains pour toutes les sources | Mention « non officiel » dans chaque publication ; avis juridique non demandé |

## Références

- Jolpica : https://github.com/jolpica/jolpica-f1
- OpenF1 : https://openf1.org/docs/ et https://github.com/br-g/openf1
- FastF1 : https://docs.fastf1.dev
- F1DB : https://github.com/f1db/f1db
