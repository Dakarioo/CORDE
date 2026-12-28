# CORDE

*Le sport automobile, à la donnée près.*

## Direction retenue · Ligne Pure

[Explorer la nouvelle version](http://127.0.0.1:5173/#D) · [Comparer avec la première esquisse](http://127.0.0.1:5173/#D-original) · [Dossier de conception](identite/directions/D_ligne_pure/README.md)

La nouvelle étude comprend trois angles 3D, des repères sur les pièces et une comparaison de tours simulés. Pour la tester sur le build, lancer `node test-pure.mjs` après `npm run build` dans identity-lab.

## Lancement local

```powershell
cd "C:\Users\anton\Desktop\Data_projets\CORDE\identite\identity-lab"
npm install
npm run dev
```

Ouvrir [le laboratoire](http://127.0.0.1:5173/) ou l’adresse affichée par Vite si ce port est occupé. Garder la même adresse pour retrouver ses choix dans le navigateur. Les essais ont été effectués sous Node 26.13 et npm 11.20.

- [Directions](http://127.0.0.1:5173/#directions) présente les six pistes. Ouvrir une carte puis défiler, glisser horizontalement sur la voiture ou utiliser les commandes 360° et le curseur. La touche Tab puis les flèches permettent de pivoter ou de décomposer la voiture.
- **Identité** donne accès aux six éléments de marque. Le cœur d’une carte retient la piste entière. Celui d’un élément retient uniquement cet élément.
- [Comparer](http://127.0.0.1:5173/#comparer) permet d’isoler des lettres, d’attribuer des étoiles et de noter ses observations. Cliquer sur la note active pour l’effacer.
- [Favoris](http://127.0.0.1:5173/#favoris) regroupe les éléments choisis. L’export JSON inclut aussi les notes et les réglages des six directions.

Le dossier identite est à conserver entier. Le laboratoire importe les dossiers voisins directions et assets. Aucun compte, serveur de données ou service distant n’est nécessaire à l’exécution.

## Site

L’application de [web](web/README.md) raconte la monoplace C–01 en 3D, au rythme du défilement, puis ouvre les analyses du moteur : pilotes, écuries, Grands Prix, télémétrie, stratégies et tendances. Sa version publique utilise un championnat fictif. État et limites : [bilan de la phase 04](web/reports/PHASE_04_FINAL_REPORT.md).

```powershell
cd "C:\Users\anton\Desktop\Data_projets\CORDE\web"
npm install
npm run dev
```

## Moteur de données

Le moteur Python de [data-engine](data-engine/README.md) collecte, contrôle et publie les données de Formule 1 sous forme de fichiers JSON. Il est indépendant du laboratoire d’identité. Il compare aussi des pilotes, des tours, des rythmes de course et des stratégies, avec leurs incertitudes. État et limites : [bilan de la phase 03](data-engine/reports/phase_03/PHASE_03_FINAL_REPORT.md).

## Repères

[Rapport de phase](identite/PHASE_00_REPORT.md) · [Grille](identite/comparisons/Grille.png) · [Modèle Blender](identite/assets/blender/C01.blend) · [Export web](identite/assets/models/C01.glb) · [Système visuel](identite/design-system/README.md)

Depuis identity-lab, `npm run build` vérifie TypeScript et produit dist. Avec Chrome installé et le serveur actif sur 127.0.0.1:5173, `npm test` parcourt le laboratoire dans une session isolée et régénère les captures de comparaison. Après compilation, `node measure.mjs` lance temporairement la prévisualisation locale sur le port 4183 et mesure une séquence de défilement.

