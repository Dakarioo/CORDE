# Phase 05C : des données réelles publiables

**CORDE peut désormais publier de vrais résultats, de 2010 à 2026, sans attendre Jolpica ni OpenF1.** Ils viennent de F1DB, dont la licence CC BY 4.0 permet la redistribution. Le site est construit, contrôlé et testé. L'adresse publique montre encore la démonstration : la mise en ligne attend l'accord explicite du propriétaire.

## Avant et après

| | Avant | Après |
| --- | --- | --- |
| Données réelles publiables | Aucune | 161 fichiers, 352 Grands Prix |
| Source nécessaire | Jolpica, pour chaque fichier | F1DB seule |
| Actualisation publique | Impossible sans accord | Prête, à chaque version de F1DB |
| Tours et télémétrie | Sur le poste | Sur le poste, inchangé |
| Contrat des exports | 1.2.0 | 1.3.0, compatible |

## Réponses aux points demandés

| Sujet | Résultat | Détail |
| --- | --- | --- |
| État de départ | Chaque fichier dépendait de Jolpica | [Audit](PHASE_05C_INITIAL_AUDIT.md) |
| F1DB | Depuis 1950, une version par course, médiane de 6 h après le départ en 2026 | [Étude](F1DB_SOURCE_STUDY.md) |
| Réconciliation | 31 pilotes, 14 écuries et 26 circuits prouvés ; points et classements identiques de 2023 à 2026 | [Comparaison](F1DB_JOLPICA_COMPARISON.md) |
| Connecteur | Version figée, empreinte, licence et schéma vérifiés | [Connecteur](F1DB_CONNECTOR_REPORT.md) |
| Migration | Deux chaînes séparées, aucune licence mêlée | [Migration](SOURCE_MIGRATION_REPORT.md) |
| Droits | F1DB ouverte pour deux catégories, les autres sources fermées | [Droits](PUBLIC_DATA_RIGHTS.md) |
| Site | Complet pour les résultats, clair sur ce qui manque | [Site historique](PUBLIC_REAL_DATA_REPORT.md) |
| Automatisation | Répétée depuis un clone, jamais lancée sur GitHub | [Actualisation](AUTOMATIC_REFRESH_REPORT.md) |
| Essais | 465, 210, 302 et 16 réussis | [Essais](REAL_DATA_TEST_RESULTS.md) |

## Données autorisées et données bloquées

| Autorisées, sous licence CC BY 4.0 | Bloquées, faute d'accord |
| --- | --- |
| Calendriers, résultats, sprints, qualifications | Temps au tour et secteurs |
| Classements, arrêts, motifs d'abandon | Relais, pneus, rythme de course |
| Statistiques de pilotes, écuries et circuits, duels, tendances | Télémétrie, météo |

## Critères d'acceptation

| Critère | État |
| --- | --- |
| F1DB étudiée sérieusement | Atteint |
| Connecteur fonctionnel | Atteint |
| Données réconciliées, identifiants cohérents | Atteint de 2023 à 2026 ; contrôles internes seulement de 2010 à 2022 |
| Données traçables, indicateurs reproductibles | Atteint |
| Licences appliquées, contrôles de publication | Atteint, refus vérifiés |
| Actualisation automatique | **Partiel** : commandes répétées, workflow jamais exécuté sur GitHub |
| Site avec une source réelle autorisée | Atteint en local ; en ligne, non démontré |
| Tests existants conservés | Atteint |
| Modifications sur `main`, sans co-auteur artificiel | Atteint |

## Problèmes rencontrés

Les essais ont trouvé cinq défauts, tous corrigés. Trois comptaient vraiment : des pages en erreur pour une saison sans course, un nombre de tours inconnu affiché comme zéro, et un dictionnaire publié qui citait la mauvaise source. La liste est dans [les essais](REAL_DATA_TEST_RESULTS.md#défauts-trouvés-par-les-essais).

## Limites

- F1DB est fournie sans garantie sur les droits éventuels de tiers. Le risque est réduit, pas nul, et cette lecture n'est pas un avis juridique.
- Les saisons de 2010 à 2022 n'ont pas été comparées à une seconde source.
- Trois temps de Q2 de São Paulo 2024 sont probablement faux dans F1DB. Ils sont publiés tels quels et signalés.
- Si Jolpica et OpenF1 donnaient un jour leur accord, la chaîne détaillée ne couvrirait que 2023 à 2026. Le moteur refuserait alors de remplacer le site, pour ne pas perdre 2010 à 2022 : il faudra savoir publier les deux chaînes ensemble.
- GitHub suspend les horaires d'un dépôt public après 60 jours sans activité.

## Améliorations possibles

1. Publier les deux chaînes côte à côte, avec leur licence propre, si les accords arrivent.
2. Signaler les trois temps de Q2 au projet F1DB.
3. Étendre l'historique avant 2010, après étude des barèmes anciens.

## Décisions du propriétaire

| Décision | Recommandation |
| --- | --- |
| Mettre en ligne le site historique | Oui, après avoir relu [les droits](PUBLIC_DATA_RIGHTS.md). [Quatre étapes](PUBLIC_REAL_DATA_REPORT.md#mettre-en-ligne) |
| Envoyer les demandes à Jolpica et OpenF1 | Oui, si les tours et la télémétrie doivent un jour être en ligne. [Messages à jour](../phase_05b/PROVIDER_PERMISSION_REQUESTS.md) |
| Garder les 39 réponses réelles de Jolpica et d'OpenF1 dans les tests publics | Attendre leur réponse, comme en phase 05B |
| Choisir une licence pour le code | Oui, limitée au code |

## Commits

| Commit | Contenu |
| --- | --- |
| `27b38e3` | Chaîne historique F1DB |
| `1751d6f` | Site avec les seuls exports historiques |
| `c253386` | Workflow d'actualisation |
| `47ad5c4` | Fuseaux horaires sous Windows |
| `9ea8d49` | Saison sans course |
| `d56a0eb` | Source des indicateurs |
| `9fff522` | Nombre de tours inconnu |
| `759e957` | Dates sans heure dans le contrat |
| `9549500` | Rapports et README |

## Vérification en ligne

Faite le 29 décembre 2026, après l'envoi de `9549500` sur `main`.

| Contrôle | Résultat |
| --- | --- |
| Workflow « Vérifier le moteur » | Réussi, 465 tests |
| Workflow « Publier le site » | Réussi : tests, navigateurs, déploiement, relecture |
| Refus des exports étiquetés Jolpica et OpenF1, sur GitHub | Obtenus, source nommée |
| Adresse publique | Démonstration, commit `9549500` |
| `data/v1/manifest.json` et résultats 2026 | 404 : aucune donnée réelle en ligne |
| Pages du site public, sur ordinateur | 24 essais sur 24 |
| Variables et Releases du dépôt | Aucune |

## Verdict

**Objectif atteint pour les données et le site, à démontrer en ligne.** Le verrou de départ était la dépendance à Jolpica : elle a disparu pour tout ce qui est public. Les droits sont documentés, les refus vérifiés, et chaque fichier dit d'où il vient. Il reste une étape que cette phase ne pouvait pas franchir seule : la première publication réelle, qui prouvera aussi l'automatisation.
