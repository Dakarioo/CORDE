# Actualisation automatique

La chaîne est écrite et testée hors de GitHub. **Elle reste éteinte** : les variables `CORDE_SCHEDULE` et `CORDE_PAGES` n'existent pas, et leur création revient au propriétaire.

## La chaîne

```mermaid
flowchart LR
    A[Déclencheur<br>GitHub Actions] --> B[Collecte<br>de ce qui manque]
    B --> C[(Bronze)] --> D[(Silver)] --> E[(Gold)]
    E --> F{Contrôles<br>de qualité}
    F -->|échec| X[Version précédente<br>conservée]
    F -->|réussite| G[Publication complète<br>privée]
    G --> H{Droits par fichier}
    H -->|aucun accord| X
    H -->|autorisés| I[Release data-public]
    I --> J[Build React<br>et contrôle]
    J --> K[GitHub Pages]
```

| Étape | Fichier | Condition |
| --- | --- | --- |
| Collecte, transformations, contrôles | [data-pipeline.yml](../../../.github/workflows/data-pipeline.yml) | `CORDE_SCHEDULE` pour les horaires ; toujours possible à la main |
| Tri et dépôt des exports autorisés | `data-pipeline.yml`, étape « Déposer les exports autorisés » | Droits consignés pour Jolpica au moins |
| Construction et mise en ligne | [web-pages.yml](../../../.github/workflows/web-pages.yml), appelé par le précédent | `CORDE_PAGES`, et un ensemble qui a changé |

Un seul workflow écrit désormais le site. Il ne relance aucune collecte : un changement de code poussé sur `main` reprend le dernier ensemble autorisé et le reconstruit.

## Rythmes

| Déclencheur | Horaire (UTC) | Requêtes |
| --- | --- | --- |
| Quotidien | 5 h 41 | Environ 20 sans nouveauté |
| Week-end de course | Toutes les 3 h, du vendredi au lundi | Aucune si rien n'est dû : seul le calendrier déjà publié est lu |
| Entretien | Mercredi, 4 h 23 | Relecture des saisons passées et test du contrat des fournisseurs |
| Manuel | À la demande | Selon l'action |

Une course est demandée quatre heures après sa fin théorique, donc bien après la fenêtre « en direct » réservée aux abonnés d'OpenF1.

## Quotas

| Fournisseur | Limite annoncée | Réglage de CORDE | Un Grand Prix |
| --- | --- | --- | ---: |
| Jolpica | 4 par seconde, 500 par heure | 1 par seconde, 18 par minute, 400 par heure | 15 requêtes |
| OpenF1 | 3 par seconde, 30 par minute | 2 par seconde, 25 par minute | 33 requêtes |

La limite de 18 par minute est nouvelle. Le mainteneur de Jolpica conseille « around 20 requests per minute » et envisage d'en faire la règle ([discussion 453](https://github.com/jolpica/jolpica-f1/discussions/453#discussioncomment-20546787)). En cas de refus temporaire, le moteur attend la durée demandée par le serveur.

## Si une étape échoue

| Panne | Effet sur le site |
| --- | --- |
| Fournisseur muet ou quota dépassé | Aucun : nouvelle tentative à l'exécution suivante |
| Contrôle de qualité bloquant | Aucun : la publication est refusée |
| Un Grand Prix en échec parmi plusieurs | Les autres sont publiés |
| Silver absent du cache | Aucun : le moteur refuse de publier des fichiers de saison incomplets |
| Historique local plus pauvre que le site en ligne | Aucun : l'ensemble est refusé |
| Droit manquant pour un fichier | Le fichier est retenu ; le site l'annonce comme non autorisé |
| Build, contrôle ou test en échec | Aucun : rien n'est envoyé |
| Vérification en ligne en échec | Le workflow passe au rouge : revenir en arrière |

Chaque échec déclenche le courriel de GitHub.

## Saison 2027

Le 29 décembre 2026, Jolpica ne publiait encore aucune course pour 2027. Le moteur accepte cette réponse vide : c'est un cas testé.

| Moment | Ce qui se passe |
| --- | --- |
| 1er janvier 2027 | `corde refresh` prend l'année en cours : la saison est demandée chaque jour, sans rien publier |
| Publication du calendrier | Le calendrier apparaît sur le site, les courses sont à venir |
| Après chaque course | Le Grand Prix est collecté, contrôlé, puis ajouté. Les précédents ne sont pas redemandés |
| Nouveau pilote, circuit ou écurie | Une identité est créée. Un rapprochement douteux arrête ce Grand Prix au lieu de deviner |

OpenF1 annonce la disparition de `country_code` et `pit_duration` après 2026. Le moteur ne les utilise pas. Le test hebdomadaire du contrat signalera tout autre changement de format.

## Amorcer la chaîne sur GitHub

L'historique complet se trouve sur le poste local. Le cache de GitHub ne contient qu'un Grand Prix d'essai. Le recollecter en entier demanderait environ 4 500 requêtes. Or Jolpica prévient que relire tout l'historique par l'API peut conduire à restreindre l'accès, et renvoie vers ses exports CSV et SQL ([discussion 412](https://github.com/jolpica/jolpica-f1/discussions/412)).

| Solution | Effort | Avis |
| --- | --- | --- |
| Actualiser depuis le poste, puis déposer l'ensemble | Trois commandes après chaque course | **Conseillée au départ** : aucune collecte en double, tout est déjà prêt |
| Déposer Bronze et Silver dans un dépôt privé, lu par le workflow | Un dépôt et un jeton d'accès à créer | À envisager ensuite, pour une automatisation complète |
| Importer les exports CSV de Jolpica | Un connecteur à écrire | Bonne piste à long terme |
| Tout recollecter depuis GitHub | Plusieurs exécutions | À éviter |

Depuis le poste, une fois les droits consignés et la première bascule faite :

```powershell
cd data-engine
uv run corde refresh
uv run corde public
uv run python scripts/publication_store.py save --public
gh workflow run web-pages.yml --ref main
```

Si les deux sources sont autorisées, ne pas créer `CORDE_SCHEDULE` avant d'avoir amorcé l'historique sur GitHub : l'ensemble préparé là-bas serait plus pauvre que le site, donc refusé, avec un courriel d'échec chaque jour.

Cette précaution est inutile avec Jolpica seul. Les fichiers viennent alors des résultats de saison, que GitHub sait recharger en 74 requêtes.

## Ce qui n'a pas été essayé sur GitHub

L'écriture d'une Release, l'appel du workflow du site par le pipeline et les horaires n'ont jamais tourné pour de vrai. Ils demandent soit des droits, soit les deux variables. Leur contenu est vérifié par les tests et par actionlint ; l'étape de dépôt est exécutée dans bash avec de faux outils.
