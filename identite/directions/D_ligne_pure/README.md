# D — Ligne Pure · Étude 02

[Ouvrir Ligne Pure](http://127.0.0.1:5173/#D) · [Revoir la première esquisse](http://127.0.0.1:5173/#D-original) · [Revenir au laboratoire](http://127.0.0.1:5173/#directions)

![Studio C–01](../../comparisons/D-studio.png)

## Décision de design

Ligne Pure est la direction choisie pour la suite de l’exploration visuelle. Le bandeau du laboratoire cède la place à un en-tête unique, blanc translucide. Le monogramme ouvert et les capitales espacées restent les repères de la marque. La lumière froide sur l’aluminium se retrouve dans le fond minéral. Le bleu dessine à la fois les filets de carrosserie et les commandes actives.

| Rôle | sRGB | Application |
|---|---|---|
| Blanc minéral | #f0f1f1 | Fond de référence |
| Graphite | #232527 | Titres et bouton principal |
| Bleu | #3055ab | Progression, repères et tour étudié |
| Aluminium | #b6bdc2 | Filets et surfaces secondaires |

Manrope compose le titre à graisse intermédiaire et le texte courant. IBM Plex Mono distingue les légendes et les unités. Les valeurs de temps utilisent des chiffres tabulaires.

## 01 · Monoplace

Les trois angles exploitent le même modèle 3D C–01. Faire glisser la voiture ou utiliser les touches fléchées quand le canevas a le focus. Les vues [trois-quarts](../../comparisons/D-studio.png), [profil](../../comparisons/D-profil.png) et [dessus](../../comparisons/D-dessus.png) réinitialisent la rotation manuelle.

Le défilement et le curseur commandent la même progression. Les repères + sont projetés depuis les pivots de la C–01. Ils ouvrent trois étapes.

| Étape | Position | Grandeur illustrative |
|---|---|---|
| [Pneumatiques](../../comparisons/D-pneus.png) | 40 % | Température du pneu avant gauche |
| [Aérodynamique](../../comparisons/D-ailes.png) | 67 % | Vitesse en courbe |
| [Motorisation](../../comparisons/D-moteur.png) | 100 % | Régime moteur |

L’écran conserve les commandes manuelles en mouvement réduit. En l’absence de WebGL, le laboratoire présente deux vues fixes de secours de la première livrée, sans rotation ni repères 3D.

## 02 · Chronométrie

![Chronométrie](../../comparisons/D-chrono.png)

Comparer le tour 08 ou 09 au tour 07. Les trois canaux disponibles sont la vitesse, l’accélérateur et le freinage. Survoler ou faire glisser la trace, utiliser le curseur au clavier ou sélectionner un secteur. La position sur le circuit, les valeurs et le point bleu partagent une abscisse en mètres. L’interpolation cubique utilise les mêmes tangentes pour le tracé et le relevé.

Le circuit de cinq kilomètres et les chronos sont fictifs. La trace de vitesse, les signaux illustratifs et les temps de secteur servent à éprouver la lisibilité. Les chronos sont fournis séparément et ne résultent pas d’une simulation physique.

## 03 · Identité

La [fiche](../../comparisons/D-identite.png) garde les favoris et la note du laboratoire. Le lien en pied de page donne accès à la première esquisse. Les cinq autres directions restent accessibles par le bouton Laboratoire.

## Sources et vérification

- Experience.tsx et pure.css définissent la nouvelle scène, la navigation et les interactions. Landing.tsx conserve la première version.
- Timing.tsx et timing.css contiennent la démonstration de lecture du tour et ses valeurs locales. Aucun service de données n’est connecté.
- direction.json conserve les tokens partagés. Le [monogramme vectoriel](../../assets/logos/D.svg) et la [source Blender](../../assets/blender/C01.blend) restent communs aux deux versions D.
- Les modules partagés se trouvent dans identity-lab/src. La scène Three.js calcule les vues, le cadrage et la position des repères. Les trois miniatures locales proviennent du rendu WebGL.
- Après `npm run build`, la commande `node test-pure.mjs` depuis identity-lab ouvre une prévisualisation temporaire sur le port 4183 et vérifie Ligne Pure dans Chrome. [Résultats](../../comparisons/D-tests.json) · [Exemple mobile](../../comparisons/D-moteur-390.png).

Les essais ont utilisé des fenêtres de navigateur redimensionnées. Les téléphones physiques, Firefox et Safari restent à contrôler. Les limites géométriques de la C–01 figurent dans le [rapport initial](../../PHASE_00_REPORT.md).

