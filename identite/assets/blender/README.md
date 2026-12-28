# C01

Ouvrir C01.blend pour examiner les 17 pivots. Chaque sous-ensemble possède un maillage multi-matière. La version v1 conserve le premier biseau des miroirs. Le fichier actif et son export sans suffixe utilisent la correction.

Le script c01.py reconstruit la voiture depuis les sections, anneaux, profilés et assemblages. Il repart d'une scène vide, donc utiliser un processus Blender indépendant. Le script posters.py ajoute un studio temporaire à la source. Il lit les six JSON et produit les images PNG dans identite/.work. Lancer les commandes depuis la racine CORDE dans une copie de travail si vous souhaitez conserver les exports actuels.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
New-Item -ItemType Directory -Force -Path identite/.work | Out-Null
& $blender -b --factory-startup --python-exit-code 1 -P identite/assets/blender/c01.py -- export
& $blender -b --factory-startup identite/assets/blender/C01.blend --python-exit-code 1 -P identite/assets/blender/posters.py
Set-Location identite/identity-lab
node posters.mjs
```

La commande d’export sauvegarde la source, exporte, réimporte, mesure puis compare sans réenregistrer la scène réimportée. L’animation est calculée dans le navigateur. Les affiches Blender sont des prises de vue indépendantes. Les vues éclatées de secours proviennent du rendu web via snapshots.mjs avec Vite actif, puis copie des fichiers .webp de .work vers public.

