# Bilan de la phase 01

28 décembre 2026.

## Résultat

Le moteur fonctionne de bout en bout sur des données réelles : API, Bronze, Silver, Gold, contrôles et publication. Deux Grands Prix de 2026 sont publiés localement (Qatar et Abu Dhabi). Un troisième, Silverstone, a servi de vérification.

Les temps, résultats et meilleurs tours recalculés sont identiques aux valeurs officielles sur les trois Grands Prix. Le détail et les exceptions figurent dans [04_DATA_QUALITY.md](04_DATA_QUALITY.md).

L'automatisation est écrite mais n'a jamais tourné sur GitHub, faute de dépôt distant.

## Critères d'acceptation

| Critère | État | Preuve |
| --- | --- | --- |
| Sources évaluées sur des éléments vérifiables | Atteint | [01_SOURCE_AUDIT.md](01_SOURCE_AUDIT.md) distingue testé et documenté |
| Au moins deux connecteurs | Atteint | Jolpica et OpenF1, testés avec et sans réseau |
| Bronze, Silver, Gold | Atteint | `uv run corde demo` |
| Chargement sans doublon | Atteint | Seconde exécution : aucune requête, publication inchangée |
| Modèles documentés | Atteint | 23 tables, dictionnaire généré et testé |
| Tests automatisés | Atteint | 121 tests sans réseau, 2 avec réseau |
| Indicateurs reproductibles | Atteint | Reconstruction hors ligne dans un dossier vierge : mêmes empreintes SHA-256 |
| Limites et blocages signalés | Atteint | Section suivante |
| Aucune interface | Atteint | |
| Actualisation par GitHub Actions | Incomplet | Écrite, analysée et simulée localement ; jamais exécutée sur GitHub |
| Publication atomique | Atteint | Cinq types d'échec testés, plus une panne réseau simulée |

## Incomplet ou bloqué

| Sujet | État | Pour avancer |
| --- | --- | --- |
| GitHub Actions et Pages | Jamais exécutés | Créer le dépôt, lancer `data-refresh` à la main, puis activer `CORDE_PAGES` |
| Accord d'OpenF1 pour un site public | L'offre gratuite indique « Personal use » | Poser la question au projet avant toute mise en ligne |
| FastF1 | Tours et télémétrie réservés aux abonnés F1TV | Décision à prendre si les saisons 2018 à 2022 deviennent nécessaires |
| Sprints et essais libres | Non chargés | Étendre les codes de séance |
| Performance par circuit | Méthode écrite, une seule édition par circuit | Charger d'autres saisons |
| Course interrompue par un drapeau rouge | Drapeau rouge lu en qualifications à Abu Dhabi, jamais en course | Charger une course interrompue |
| Course sous la pluie | Jamais chargée | À inclure dans le prochain lot |
| Report de course | L'identifiant du Grand Prix changerait | Correction manuelle si le cas se présente |

## Ce que les données réelles ont appris

Le premier Grand Prix passait tous les contrôles. Les deux suivants ont révélé trois défauts, dont un chez OpenF1 et une erreur silencieuse dans notre code. Une relecture en a trouvé d'autres, dont une surveillance qui aurait déclaré les données à jour au début de la saison 2027. Chaque défaut est corrigé et couvert par un test.

La conclusion pratique : charger les 20 Grands Prix restants de 2026 par petits lots, en lisant les alertes, avant de construire une page qui en dépend.

## Skills employés

| Skill | Usage |
| --- | --- |
| `ponytail` | Limiter le code au besoin ; pas de connecteur F1DB, d'ORM ni d'orchestrateur |
| `mattpocock-skills` (modules `tdd`, `codebase-design`, `domain-modeling`) | Points de test, interfaces courtes, vocabulaire métier |
| `reportwriter-pro` | Rédaction et contrôle des rapports |

Le module `tdd` recommande de valider les points de test avec le commanditaire. Cela n'a pas été fait. Les points choisis sont la ligne API vers publication, les règles de lecture et le magasin de publication.

`ssis-etl-expert` a été lu puis écarté, car il ne traite que de SSIS. Aucun skill installé ne couvre DuckDB, Polars ou la qualité des données en Python.

## Livrables

| Élément | Emplacement |
| --- | --- |
| Moteur et commandes | `data-engine/src/corde`, [README.md](../README.md) |
| Rapports 01 à 06 | `data-engine/reports` |
| Contrats de données | `data-engine/contracts/v1` |
| Workflows | `.github/workflows` |
| Exclusions Git à la racine | `.gitignore` |

`identite` et le README de la racine n'ont pas été modifiés. Aucun dépôt Git n'a été créé et rien n'a été publié en ligne.

## Feuille de route

1. **Mise en ligne technique.** Obtenir la réponse d'OpenF1, créer le dépôt, exécuter les workflows, vérifier une actualisation complète.
2. **Saison 2026.** Charger les 20 Grands Prix restants par lots, soit environ 640 requêtes, en traitant chaque alerte.
3. **Sprints.** Ajouter les séances de sprint, présentes sur 6 week-ends en 2026.
4. **Saisons 2023 à 2025.** Rendre utilisables la performance par circuit et l'évolution des écuries.
5. **Historique depuis 1950.** Résultats seuls, avec Jolpica ou F1DB.
6. **Site.** Commencer par une page de Grand Prix fondée sur les contrats `v1`.

Avant mars 2027, vérifier que l'exécution programmée est toujours active : GitHub la suspend après 60 jours sans activité dans un dépôt public.
