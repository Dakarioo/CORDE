# Stratégie GitHub Actions

**Le traitement ciblé a été exécuté deux fois sur GitHub le 28 décembre 2026, avec succès.** Il a collecté un Grand Prix depuis une machine neuve, puis l'a retrouvé en cache sans une seule requête. Les trois rythmes programmés, le retour arrière à distance et le déploiement sur Pages n'ont jamais tourné.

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

1. Lecture des droits avec `corde rights`. Tant qu'aucune source n'autorise la redistribution, aucune étape publique ne s'exécute.
2. Reprise du cache : Bronze, Silver, journal et publication.
3. Reprise de la dernière publication : depuis la Release `data-publication` si les droits le permettent, sinon depuis le cache. Si la Release existe mais ne peut pas être lue, l'exécution s'arrête : repartir de zéro remplacerait le site par un jeu amputé.
4. Commande `corde` demandée.
5. Conservation de la nouvelle publication dans le cache, et dans la Release si les droits le permettent.
6. Tri des exports autorisés avec `corde public`, puis dépôt dans la Release `data-public` s'ils ont changé.
7. Bilan dans le résumé de l'exécution ; journal et contrôles en artefact pendant 30 jours, sans le journal des valeurs modifiées.
8. Construction du site par `web-pages.yml`, soumise à la variable de dépôt `CORDE_PAGES`. Depuis la phase 05B, lui seul écrit GitHub Pages.
9. Échec si la commande a échoué ou si la dernière course manque depuis plus de 36 h. GitHub envoie alors un courriel.

## Économie de requêtes

Le workflow du week-end lit d'abord le calendrier déjà publié. Cette étape n'interroge aucun fournisseur. La collecte ne démarre que si une séance est due.

Une actualisation quotidienne sans nouveauté relit la saison en cours, soit 20 requêtes en fin de saison 2026. Les saisons passées viennent du cache pendant 30 jours.

## Sécurité

| Mesure | Détail |
| --- | --- |
| Permissions | Lecture seule par défaut ; `contents: write` pour la seule Release, `pages: write` et `id-token: write` pour le seul déploiement |
| Droits sur les données | La publication complète exige tous les accords ; les exports autorisés, un accord pour chaque fichier. Aucun n'existe aujourd'hui |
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

| Exécution réelle, machine neuve | [Exécution 52308143965](https://github.com/Dakarioo/CORDE/actions/runs/52308143965) : Abu Dhabi 2026, 5 min 17 s, 122 requêtes dont 4 relancées, 99 contrôles réussis, 2 alertes, aucun échec |
| Exécution réelle, reprise du cache | [Exécution 52309289827](https://github.com/Dakarioo/CORDE/actions/runs/52309289827) : même demande, 46 s, aucune requête, publication inchangée |
| Étapes publiques | Release et Pages sautées dans les deux cas, faute de droits établis |
| Artefact | Téléchargé et relu : journal, contrôles et bilan, sans temps au tour ni télémétrie |

Reste à vérifier sur GitHub : le retour arrière, l'écriture d'une Release, le déploiement Pages et l'heure effective des déclenchements programmés.

## Coûts et limites

Limites relevées dans la documentation de GitHub le 28 décembre 2026.

| Sujet | Limite | Effet sur CORDE |
| --- | --- | --- |
| Minutes | Gratuites sur les machines standard pour un dépôt public | Environ 40 exécutions par semaine, la plupart limitées à la lecture du calendrier |
| Cache | 10 Go par dépôt, effacé après 7 jours sans usage | Une version par exécution qui écrit ; GitHub retire les plus anciennes |
| File d'attente | 100 exécutions par groupe | Très au-dessus du besoin |
| Déclenchements programmés | Branche par défaut seulement ; retards possibles ; suspendus après 60 jours sans activité dans un dépôt public | Réactiver avant la première course de l'année |
| Site Pages | 1 Go, 100 Go de trafic par mois à titre indicatif | Voir les volumes dans [WEB_EXPORT_SPECIFICATION.md](WEB_EXPORT_SPECIFICATION.md) |

Le cache n'est pas une archive. S'il expire, `corde refresh` redemande les résultats des saisons chargées, soit 74 requêtes pour 2023 à 2026. Le détail des Grands Prix manque alors dans Silver : le moteur refuse de publier, et le site garde sa version. L'action `export` le reconstruit, en redemandant aux fournisseurs ce qui manque dans Bronze. L'historique complet des versions vit donc sur le poste de travail, sauvegardé par `corde archive`. Les données brutes ne doivent pas rejoindre une Release publique.

## Mise en service

Ces étapes demandent l'accord du propriétaire du dépôt et n'ont pas été faites. L'envoi du code et les deux exécutions manuelles sont acquis.

1. Créer la variable `CORDE_SCHEDULE` avec la valeur `true` pour lancer les actualisations programmées. Elles ne mettent rien en ligne.
2. Lancer `rollback`, puis revenir à la dernière version.
3. Obtenir la réponse d'OpenF1 et de Jolpica, puis suivre [la procédure de bascule](../../web/reports/phase_05b/REAL_DATA_INTEGRATION.md#passer-aux-données-réelles). La variable `CORDE_PAGES` se crée à ce moment-là, pas avant.

L'amorçage de l'historique, les quotas et la saison 2027 sont traités dans [AUTOMATIC_REFRESH_PLAN.md](../../web/reports/phase_05b/AUTOMATIC_REFRESH_PLAN.md).
