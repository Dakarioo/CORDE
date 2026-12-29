# Actualisation automatique des données historiques

**Un nouveau workflow suit les versions de F1DB et refait le site quand il en sort une, sans modifier le code. Il est inactif tant que `CORDE_PAGES` n'existe pas.** Ses commandes ont été répétées depuis un clone neuf. Il n'a jamais tourné sur GitHub.

## Deux chemins distincts

| Déclencheur | Workflow | Collecte | Données utilisées |
| --- | --- | --- | --- |
| Code poussé sur `main` | `web-pages.yml` | Aucune | Dernier ensemble autorisé, sinon la démonstration |
| Nouvelle version de F1DB | `data-history.yml` | L'archive seulement | Nouvelle version |
| Accord futur de Jolpica et d'OpenF1 | `data-pipeline.yml` | Grands Prix manquants | Chaîne détaillée |

`data-history.yml` appelle `web-pages.yml` pour construire et déployer : un seul fichier sait publier le site. Les workflows de Jolpica et d'OpenF1 n'ont pas été activés.

## Les dix étapes

| Étape | Commande ou outil | En cas d'échec |
| --- | --- | --- |
| 1. Chercher une version | `corde f1db --due`, une requête | Arrêt, site inchangé |
| 2. Comparer | Version, moteur et contrat de l'ensemble en ligne | Rien à faire : fin |
| 3. Télécharger | `corde f1db`, seulement si une version est due | Arrêt |
| 4. Valider | Empreinte, version, schéma | Arrêt avant Bronze |
| 5. Transformer | Bronze, Silver, Gold | Arrêt |
| 6. Recalculer | Indicateurs et contrôles de saison | Arrêt si un contrôle bloque |
| 7. Trier | `corde public` : droits, licence, courses perdues | Arrêt |
| 8. Déposer | `publication_store.py save --public`, si le contenu a changé | Arrêt |
| 9. Construire et contrôler | `web-pages.yml` | Rien n'est déployé |
| 10. Déployer et relire l'adresse publique | GitHub Pages | Workflow en rouge |

Le workflow compare toujours avec ce qui est en ligne, et non avec la mémoire d'une exécution passée. Une exécution interrompue se reprend donc en la relançant.

## Horaire

Chaque nuit à 3 h 17 UTC. F1DB publie entre 3 et 30 heures après le départ d'une course, avec une médiane de 6 heures en 2026 ([mesure](F1DB_SOURCE_STUDY.md#rythme-de-publication)). Un lancement manuel reste possible.

## Garanties demandées

| Exigence | Réponse |
| --- | --- |
| Journal | Chaque chargement, modification et contrôle est écrit ; bilan gardé 30 jours |
| Reprise après erreur | Relancer suffit : l'ensemble en service ne change qu'à la dernière étape |
| Schéma incompatible | Arrêt avec le nom de la colonne |
| Historique | Version et empreinte dans chaque export ; versions gardées par F1DB |
| Exécution répétée | Même version, même contenu : aucune nouvelle publication |
| Retour arrière | `pinned = "v2026.22.0"` dans `pipeline.toml`, puis lancement manuel |
| Dernière version valide conservée | Le site n'est remplacé qu'après toutes les étapes |
| Pas de recollecte complète | Une requête sans nouveauté, cinq sinon |

Un changement de moteur ou de contrat refait aussi les exports, même sans nouvelle version.

## Répétition

Faite le 29 décembre 2026 dans un clone neuf, avec les commandes du workflow.

| Étape | Résultat |
| --- | --- |
| Droits | Historique ouvert, chaîne détaillée fermée |
| Première recherche | Version due |
| Chargement, contrôle, exports | 17 saisons, 161 fichiers |
| Seconde recherche | Rien à faire |
| Durée totale | 42 s |
| Autres fournisseurs contactés | Aucun |
| Retour de la version provisoire 2027 à la version stable | Proposé par `--due` |

La répétition a révélé une dépendance manquante : sous Windows, sans les outils de développement, les fuseaux horaires n'étaient pas installés. Elle est maintenant déclarée. Les machines Linux de GitHub n'étaient pas touchées.

L'étape de dépôt est exécutée par un test, dans bash, avec de faux outils.

## Ce qui n'est pas démontré

| Point | Pourquoi | Quand le vérifier |
| --- | --- | --- |
| Exécution sur GitHub | `CORDE_PAGES` n'existe pas | Premier lancement manuel |
| Écriture de la Release `data-public` | Elle rendrait les exports publics | Même moment |
| Déclenchement nocturne | Sans la variable, le workflow démarre mais saute son travail | Lendemain de l'activation |

GitHub suspend les horaires d'un dépôt public resté 60 jours sans activité. Ils se réactivent à la main, dans l'onglet Actions.
