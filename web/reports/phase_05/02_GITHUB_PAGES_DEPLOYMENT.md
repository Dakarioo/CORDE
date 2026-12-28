# Déploiement sur GitHub Pages

Le site de démonstration est en ligne sur https://dakarioo.github.io/CORDE/. Chaque changement du site poussé sur `main` le met à jour, si tous les contrôles réussissent.

## Le parcours d'une publication

Le workflow [web-pages.yml](../../../.github/workflows/web-pages.yml) enchaîne cinq étapes.

| Étape | Ce qu'elle fait | En cas d'échec |
| --- | --- | --- |
| Source | Choisit le commit et vérifie qu'il appartient à `main` | Arrêt |
| Tests | Appelle [web-ci.yml](../../../.github/workflows/web-ci.yml) : types, mise en forme, contrats, tests unitaires, dépendances, trois moteurs de navigateur | Rien n'est envoyé |
| Build | Construit le site, y joint le code des deux versions précédentes, contrôle chaque fichier et dresse son inventaire | Rien n'est envoyé |
| Déploiement | Envoie l'artefact contrôlé à GitHub Pages | L'ancienne version reste en ligne |
| Vérification | Relit l'adresse publique, compare chaque fichier à l'inventaire, attend que les pages servies soient à jour, puis rejoue les tests de Chrome sur le vrai site | Le workflow passe au rouge : revenir en arrière |

Les rapports et les fichiers Markdown ne déclenchent pas de publication.

## Réglages du dépôt

| Réglage | Valeur |
| --- | --- |
| Source de Pages | GitHub Actions |
| HTTPS | Imposé |
| Environnement `github-pages` | Branche `main` seulement |
| Droits par défaut des workflows | Lecture |
| Droits du job de déploiement | `pages: write`, `id-token: write` |
| Publications simultanées | Une à la fois, jamais interrompue en cours d'envoi |
| Secrets et variables | Aucun |

## Adresses directes

GitHub Pages ne connaît que des fichiers. Une application répond donc 404 à toute adresse qui n'a pas le sien. Le build écrit maintenant un fichier pour chacune des 55 adresses connues : pages fixes, pilotes, écuries et Grands Prix.

| Situation | Réponse |
| --- | --- |
| Adresse connue, avec barre finale | 200 |
| Adresse connue, sans barre finale | 301 vers la même adresse avec la barre, paramètres conservés |
| Adresse inconnue | 404, avec la page d'erreur de CORDE |

Les sélections restent dans l'adresse, par exemple `?saison=2042&gp=…`. Le partage, l'actualisation et le retour en arrière fonctionnent.

Compromis accepté : un pilote ou une course ajoutés aux données n'ont leur propre adresse qu'après un nouveau build.

## Juste après une publication

Le réseau de diffusion de GitHub peut servir une page jusqu'à dix minutes après son remplacement. Or chaque build change le nom des fichiers de code : l'ancienne page en demanderait qui n'existent plus, et resterait vide. Ce défaut a été observé sur le vrai site, après un essai de retour arrière.

| Protection | Effet |
| --- | --- |
| Code des deux versions précédentes gardé en ligne | Une page encore en cache, ou un onglet resté ouvert, trouve ses fichiers |
| Empreinte de chaque fichier repris | Un fichier modifié ou inconnu est écarté, puis tout passe par le contrôle habituel |
| Rechargement automatique, une seule fois | Un onglet plus ancien encore retrouve la version en ligne, à l'adresse demandée |
| Message en français et navigation conservée | Dernier recours si un fichier manque toujours |

La liste des fichiers de code et leurs empreintes se trouvent dans `release.json`. [keep-previous.mjs](../../scripts/keep-previous.mjs) la lit sur le site en ligne avant chaque envoi.

## Revenir en arrière

1. Ouvrir l'onglet Actions, « Publier le site », puis « Run workflow ».
2. Indiquer le commit complet à remettre en ligne. Il doit appartenir à `main`.
3. Attendre la vérification finale.

En ligne de commande :

```powershell
gh workflow run web-pages.yml --ref main -f commit=<empreinte de 40 caractères>
```

Cette procédure a été essayée le 28 décembre 2026. Le commit `0039726` était en ligne [4 min 20 s après la demande](https://github.com/Dakarioo/CORDE/actions/runs/52387720593), puis la version courante a été rétablie. Un commit étranger à `main` est [refusé dès la première étape](https://github.com/Dakarioo/CORDE/actions/runs/52385952742).

Le commit choisi repasse tous les tests. Aucun historique n'est réécrit. La prochaine modification poussée sur `main` remet la version courante en ligne : corriger ou annuler la cause avant.

Choisir de préférence un commit égal ou postérieur à `86453d2`. Un commit plus ancien se publie aussi, mais sans le code des versions précédentes : des visiteurs peuvent voir une page vide pendant dix minutes, et la vérification finale peut passer au rouge. Avant `4809232`, ni le contrôle ni l'inventaire n'existent, et la publication échoue.

## Diagnostiquer un échec

| Symptôme | Cause probable | Action |
| --- | --- | --- |
| Échec dans « tests » | Régression, ou différence entre moteurs | Lire le job du moteur concerné, rejouer avec `npm run e2e -- --project=<moteur>` |
| « contenu différent de celui qui a été accepté » | Fichier de `public/` modifié | Vérifier le changement, puis `node scripts/inspect-dist.mjs --accept` |
| « fichier non prévu », « nom réel », « source non publiable » | Une donnée interdite est entrée dans le site | Ne pas contourner. Retrouver l'origine du fichier |
| Échec du déploiement | Incident chez GitHub, ou Pages désactivé | Consulter githubstatus.com, puis relancer le job |
| Échec de la vérification | Propagation lente, ou artefact différent | Relancer le job ; s'il échoue encore, revenir en arrière |
| Workflow ignoré | Autre branche que `main` | Fusionner sur `main` |
| « Droits de redistribution non établis » | Variable `CORDE_PAGES` à `true` sans accord consigné | La supprimer. Le site en ligne n'a pas bougé |

La version en ligne se lit dans https://dakarioo.github.io/CORDE/release.json.

## Coexistence avec les données réelles

Un dépôt n'a qu'un site Pages. Depuis la phase 05B, `web-pages.yml` est le seul à l'écrire. Si la variable `CORDE_PAGES` vaut `true`, il construit le site avec les exports autorisés au lieu du championnat simulé.

**Ne pas créer `CORDE_PAGES`** avant d'avoir consigné un accord : la construction s'arrêterait en erreur. La procédure complète est décrite dans [REAL_DATA_INTEGRATION.md](../phase_05b/REAL_DATA_INTEGRATION.md).
