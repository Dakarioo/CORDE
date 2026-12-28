# Préparation à GitHub Pages

Le site est prêt à être hébergé sous `/CORDE/`, en version de démonstration. GitHub Pages n'est pas activé et aucun workflow ne publie le site. Cette activation demande une décision du propriétaire du dépôt.

## Ce qui est prêt

| Exigence | Solution | Preuve |
| --- | --- | --- |
| Sous-chemin du dépôt | Base `/CORDE/`, modifiable par la variable `CORDE_BASE` | Aucune requête ni aucun lien n'en sort |
| Pages fixes | Un fichier `index.html` par page, avec son titre | Statut 200 sur les neuf pages |
| Adresses à paramètre | `404.html` rouvre l'application | Une fiche s'ouvre directement et se recharge |
| Fichiers commençant par un tiret bas | `.nojekyll` | Présent dans le build |
| Dépendances externes | Aucune : polices, modèle et données sont servis par le site | Requêtes relevées sur trois pages |
| Liens internes | Aucun lien mort | Une adresse testée par famille de liens |

Les tests utilisent [serve-pages.mjs](../scripts/serve-pages.mjs), un petit serveur qui reproduit le comportement de GitHub Pages.

Une adresse à paramètre, comme une fiche pilote, répond avec un statut 404 avant de s'afficher. C'est la limite connue de cet hébergement pour une application. Un visiteur ne voit aucune différence, un moteur de recherche n'indexera pas ces fiches.

## Publier la démonstration

Cette version ne contient que des données inventées. Trois étapes suffiraient :

1. Activer GitHub Pages dans les réglages du dépôt, source « GitHub Actions ».
2. Ajouter un workflow qui construit `web/` et envoie `dist/`.
3. Vérifier l'adresse publique avec les tests existants.

Ces étapes n'ont pas été faites : la spécification précise que pousser le code n'autorise pas à activer Pages.

## Publier les données réelles

L'ordre compte.

1. Obtenir une réponse écrite des deux fournisseurs, puis la reporter dans `data-engine/config/sources.toml`.
2. Construire avec `npm run build -- --mode published`. La commande lit ce fichier et refuse tant que l'accord manque.
3. Réunir le site et les données dans un même envoi. Aujourd'hui, `data-pipeline.yml` prépare seulement `data/v1` : une mise en ligne remplacerait donc le site par les seules données. Il faudra y ajouter le build du site avant de créer la variable `CORDE_PAGES`.

Le troisième point est le principal travail technique restant.

## Risques

| Risque | Mesure |
| --- | --- |
| Activer `CORDE_PAGES` trop tôt | Le pipeline vérifie aussi les droits, et rien ne sort sans eux |
| Confondre démonstration et réalité | Étiquette sur chaque page, années 2041 à 2043, noms inventés |
| Marques et noms protégés | La démonstration n'en contient aucun. La version réelle citera des pilotes et des écuries : ce point est à inclure dans la demande faite aux fournisseurs |
| Données personnelles des visiteurs | Aucun cookie, aucune mesure d'audience, aucun compte |
