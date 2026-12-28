# Stratégie GitHub Actions

**Aucun workflow de données n'a été exécuté sur GitHub.** Ils sont écrits, analysés et partiellement joués sur le poste de travail. L'actualisation distante ne peut donc pas être déclarée opérationnelle.

## Déclencheurs

| Besoin | Fichier | Rythme | Commande |
| --- | --- | --- | --- |
| A. Actualisation quotidienne | `data-daily.yml` | 5 h 41 UTC | `corde refresh` |
| B. Après un Grand Prix | `data-race-weekend.yml` | Toutes les 3 h du vendredi au lundi | `corde due`, puis `corde refresh` si nécessaire |
| C. Entretien | `data-maintenance.yml` | Mercredi, 4 h 23 UTC | `pytest -m network` et `corde maintain` |
| D. Traitement ciblé | `data-manual.yml` | À la main | `refresh`, `run`, `maintain`, `export` ou `rollback` |
| Vérification du code | `data-engine-ci.yml` | Modification du moteur | Style, contrats, documentation générée, tests |

Les quatre premiers appellent le même fichier, `data-pipeline.yml`. Une correction s'y fait une seule fois.

Les trois rythmes programmés restent inactifs tant que la variable de dépôt `CORDE_SCHEDULE` ne vaut pas `true`. Envoyer le code sur GitHub ne lance donc aucune collecte et ne publie aucune donnée.

## Déroulé commun

1. Reprise du cache Bronze et du journal.
2. Reprise de la dernière publication, conservée dans la Release `data-publication`. Si elle existe mais ne peut pas être lue, l'exécution s'arrête : repartir de zéro remplacerait le site par un jeu amputé.
3. Commande `corde` demandée.
4. Conservation de la nouvelle publication, seulement si elle a changé.
5. Bilan dans le résumé de l'exécution, journal et contrôles en artefact pendant 30 jours.
6. Déploiement sur GitHub Pages, inactif tant que la variable de dépôt `CORDE_PAGES` ne vaut pas `true`.
7. Échec si la commande a échoué ou si la dernière course manque depuis plus de 36 h. GitHub envoie alors un courriel.

## Économie de requêtes

Le workflow du week-end lit d'abord le calendrier déjà publié. Cette étape n'interroge aucun fournisseur. La collecte ne démarre que si une séance est due.

Une actualisation quotidienne sans nouveauté relit la saison en cours, soit 20 requêtes en fin de saison 2026. Les saisons passées viennent du cache pendant 30 jours.

## Sécurité

| Mesure | Détail |
| --- | --- |
| Permissions | Lecture seule par défaut ; `contents: write` pour la seule Release, `pages: write` et `id-token: write` pour le seul déploiement |
| Secrets | Aucun. Le jeton fourni par GitHub suffit |
| Actions externes | Figées par empreinte de 40 caractères |
| Saisies manuelles | Transmises par variables d'environnement, jamais insérées dans un script |
| Exécutions simultanées | Groupe `corde-data` avec file d'attente (`queue: max`) : rien ne s'annule, rien ne se croise |
| Durée limite | 45 minutes pour les données, 15 pour le déploiement |

## Ce qui a été vérifié

| Vérification | Résultat |
| --- | --- |
| Syntaxe et scripts, avec actionlint 1.7.12 et shellcheck | Une seule remarque : la clé `queue`, plus récente que cet outil. Elle figure dans la documentation de GitHub |
| Permissions, verrou, empreintes, paramètres transmis | Tests automatisés |
| Étape principale | Exécutée dans bash avec un faux `uv` : six actions, échec partiel, action inconnue, saisie malveillante |
| Commandes appelées | Comparées à celles que la ligne de commande accepte |
| Conservation dans une Release | Testée avec un faux `gh` : pannes, envoi raté, purge |

Reste à vérifier sur GitHub : le cache entre deux exécutions, les droits réels du jeton, l'appel d'un workflow réutilisable avec verrou, le déploiement Pages et l'heure effective des déclenchements.

## Coûts et limites

Limites relevées dans la documentation de GitHub le 28 décembre 2026.

| Sujet | Limite | Effet sur CORDE |
| --- | --- | --- |
| Minutes | Gratuites sur les machines standard pour un dépôt public | Environ 40 exécutions par semaine, la plupart limitées à la lecture du calendrier |
| Cache | 10 Go par dépôt, effacé après 7 jours sans usage | Une version par exécution qui écrit ; GitHub retire les plus anciennes |
| File d'attente | 100 exécutions par groupe | Très au-dessus du besoin |
| Déclenchements programmés | Branche par défaut seulement ; retards possibles ; suspendus après 60 jours sans activité dans un dépôt public | Réactiver avant la première course de l'année |
| Site Pages | 1 Go, 100 Go de trafic par mois à titre indicatif | Voir les volumes dans [WEB_EXPORT_SPECIFICATION.md](WEB_EXPORT_SPECIFICATION.md) |

Le cache n'est pas une archive. S'il expire, `corde refresh` redemande les résultats des saisons chargées, soit 74 requêtes pour 2023 à 2026, et les Grands Prix déjà publiés restent en ligne. En revanche, `export` échouera proprement, car il ne lit que Bronze. L'historique complet des versions vit donc sur le poste de travail, sauvegardé par `corde archive`. Les données brutes ne doivent pas rejoindre une Release publique.

## Mise en service

Ces étapes demandent l'accord du propriétaire du dépôt et n'ont pas été faites.

1. Obtenir la réponse d'OpenF1 sur l'usage dans un site public.
2. Pousser `CORDE` sur la branche `main`.
3. Lancer `Traitement ciblé` avec `refresh`, puis lire le bilan.
4. Relancer la même action : la publication doit rester inchangée.
5. Lancer `rollback`, puis revenir à la dernière version.
6. Créer la variable `CORDE_SCHEDULE` avec la valeur `true` pour lancer les actualisations programmées.
7. Créer la variable `CORDE_PAGES`, choisir « GitHub Actions » comme source de Pages et vérifier une page publiée.
