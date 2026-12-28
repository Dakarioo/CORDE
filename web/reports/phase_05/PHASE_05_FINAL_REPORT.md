# Phase 05 : bilan

## En bref

CORDE est en ligne : https://dakarioo.github.io/CORDE/. Le site public montre un championnat simulé, signalé comme tel sur chaque page. Aucune donnée d'OpenF1 ni de Jolpica n'y figure.

| Contrôle | Résultat |
| --- | ---: |
| Essais de navigateur contre l'adresse publique, trois moteurs | 302 sur 302 |
| Fichiers en ligne identiques à l'artefact contrôlé | 552 sur 552 |
| Tests unitaires et de pages | 178 sur 178 |
| Tests du moteur Python | 375 sur 375 |
| Défauts d'accessibilité relevés par axe | 0 |

Verdict : phase validée, avec trois réserves. Le site n'a pas été essayé sur un appareil Apple ou Android physique, ni avec un lecteur d'écran. Et les données réelles attendent toujours l'accord des fournisseurs.

## État initial

La phase 04 était terminée et poussée sur `main`, sans modification en attente. Le site fonctionnait sur le poste, avec ses tests, mais n'était publié nulle part. Les fiches de pilotes, d'écuries et de Grand Prix auraient répondu par un statut 404. Seul Chrome avait été essayé. [Audit complet](01_PRODUCTION_AUDIT.md)

## Travaux réalisés

| Axe | Résultat | Détail |
| --- | --- | --- |
| Publication | Workflow complet, de la vérification du commit à la relecture du site en ligne | [02](02_GITHUB_PAGES_DEPLOYMENT.md) |
| Scène 3D | Même image, 68 Ko de code en moins, voiture visible plus tôt | [03](03_3D_OPTIMIZATION.md) |
| Performances | Premier titre immédiat, curseur de télémétrie allégé | [04](04_WEB_PERFORMANCE.md) |
| Navigateurs | Firefox et WebKit ajoutés à Chrome | [05](05_CROSS_BROWSER_TESTS.md) |
| Accessibilité | Trois défauts trouvés à la main et corrigés | [06](06_ACCESSIBILITY_AUDIT.md) |
| Données | Contrôle de chaque fichier avant l'envoi | [07](07_DATA_PUBLICATION_SECURITY.md) |
| Référencement | Titres, image de partage, mentions, signature | [08](08_SEO_AND_BRANDING.md) |
| Portfolio | Étude de cas prête à reprendre | [09](09_PORTFOLIO_CASE_STUDY.md) |
| Validation | Résultats et critères d'acceptation | [10](10_RELEASE_VALIDATION.md) |

Toutes les fonctions de la phase 04 sont conservées. Le dossier `identite/` et le moteur Python n'ont pas changé : dans `data-engine/`, seuls un test des workflows et une phrase du README ont été modifiés.

## Améliorations mesurées

| Mesure | Avant | Après |
| --- | ---: | ---: |
| Code de la 3D, compressé | 321 Ko | 254 Ko |
| Voiture visible, téléphone simulé | 3,2 s | 2,8 s |
| Titre de l'accueil affiché, mobile simulé | 1,0 s | 0,3 s |
| Note Lighthouse de l'accueil, mobile, sur ce poste | 52 | 75 |
| Calcul par déplacement du curseur | 25,7 ms | 11,3 ms |
| Adresses qui répondent 200 | 10 | 55 |

Sur l'adresse publique, Lighthouse donne 74 à l'accueil sur mobile, 89 sur ordinateur, et 99 ou 100 aux pages de données essayées.

La préparation de la scène bloque encore un processeur lent pendant plus d'une seconde. C'est le principal point à surveiller sur un téléphone d'entrée de gamme.

## Problèmes rencontrés

1. **Firefox sans carte graphique.** La première publication s'est arrêtée avant l'envoi, comme prévu en cas d'échec. Les huit essais 3D sont sautés dans ce seul cas.
2. **Une vérification trop stricte.** Le vrai site répond en HTTP/2, où un message de la console change. Un essai a échoué après la mise en ligne, puis a été corrigé.
3. **Un moteur qui plante.** WebKit s'arrêtait pendant le fondu entre deux pages. Les fondus y sont désactivés.
4. **Une page vide après une publication.** Le réseau de GitHub garde une page dix minutes, mais ses fichiers de code avaient déjà disparu. L'essai de retour arrière l'a montré. Le code des deux versions précédentes reste maintenant en ligne, et la vérification laisse aux serveurs le temps de changer de version.
5. **Un défaut révélé par hasard.** Deux serveurs de développement lancés ensemble se gênaient. L'écran d'erreur obtenu a montré qu'un fichier de code manquant pouvait effacer tout le site. Les deux causes sont corrigées.

## Publication

| Élément | État |
| --- | --- |
| Adresse vérifiée | https://dakarioo.github.io/CORDE/ |
| GitHub Pages | Activé pendant la phase, source GitHub Actions, HTTPS imposé |
| Déploiement | [Réussi de bout en bout](https://github.com/Dakarioo/CORDE/actions/runs/52390506167), commit `4fa65e7` |
| Retour arrière | [Essayé pour de vrai](https://github.com/Dakarioo/CORDE/actions/runs/52387720593) : version antérieure en ligne en 4 min 20 s. L'essai a révélé le quatrième problème ci-dessus, corrigé depuis |
| Variables `CORDE_PAGES` et `CORDE_SCHEDULE` | Absentes, à ne pas créer sans décision |

## Droits des fournisseurs

La situation n'a pas changé. Jolpica et OpenF1 diffusent leurs données sous licence CC BY-NC-SA 4.0, et aucun des deux n'a confirmé qu'une publication d'exports dérivés lui convient. Trois verrous restent en place : la configuration des sources, le refus du build et le contrôle de l'artefact.

Un point demande une décision du propriétaire. Des réponses réelles, réduites à cinq pilotes, servent aux tests du moteur et sont publiques dans le dépôt depuis la phase 01. Leur licence et leur origine sont indiquées. [Détail](01_PRODUCTION_AUDIT.md#constats-sur-les-fichiers-suivis)

## Limites

- Aucun essai sur iPhone, iPad, Mac ou téléphone Android physiques.
- Aucun essai avec un lecteur d'écran, donc aucune déclaration de conformité.
- Les mesures viennent d'un poste partagé et de téléphones simulés.
- Un pilote ajouté aux données n'a son adresse qu'après un nouveau build.
- La console signale une horloge de Three.js bientôt remplacée. La correction dépend de React Three Fiber.

## Recommandations

| Ordre | Action | Qui |
| ---: | --- | --- |
| 1 | Ouvrir le site sur un iPhone et un téléphone Android, avec la [procédure proposée](05_CROSS_BROWSER_TESTS.md#ce-qui-na-pas-été-essayé) | Propriétaire |
| 2 | Écrire à Jolpica et à OpenF1, en citant les exports et les données de test | Propriétaire |
| 3 | Choisir une licence pour le code et remplir la description du dépôt | Propriétaire |
| 4 | Parcourir le site avec NVDA ou VoiceOver | Propriétaire ou relecteur |
| 5 | Réunir site et données dans un même envoi, si l'accord arrive | Développement |

## Commits

| Commit | Type | Contenu |
| --- | --- | --- |
| `7de960f` | perf(3d) | Modèle demandé avec son code, Drei retiré |
| `eaed0b5` | perf(charts) | Partie fixe des graphiques gardée quand le curseur bouge |
| `b98127a` | feat(web) | Une page et des métadonnées par adresse |
| `cc90e1a` | fix(router) | Reprise quand le site est republié pendant une visite |
| `571e796` | fix(a11y) | Écrans de 320 pixels, espacement du texte, liens dans le texte |
| `4809232` | feat(deploy) | Workflow de publication et contrôle de l'artefact |
| `d63f120` | test(web) | Firefox, WebKit, liens directs et site public |
| `991e888` | test(web) | Essais 3D sautés sous Firefox sans WebGL |
| `0039726` | test(web) | Message 404 de HTTP/2 accepté |
| `064aeda` | perf(web) | Premier titre affiché d'emblée |
| `86453d2` | fix(deploy) | Code des deux versions précédentes gardé en ligne |
| `4fa65e7` | fix(deploy) | Délai laissé aux serveurs de Pages avant de juger un fichier |

Les rapports, le README et les captures forment un dernier commit, sans effet sur le site.

Tous portent l'identité Git du propriétaire. Aucun ne mentionne d'assistant, et aucun envoi n'a été forcé.
