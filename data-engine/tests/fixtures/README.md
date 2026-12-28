# Données de test

`abu_dhabi_2026/` contient des **réponses réelles**, collectées le 28 décembre 2026 puis réduites à cinq pilotes par
`scripts/make_fixtures.py`. `ORIGIN.json` donne l'URL et la date de chaque fichier. Le cadre de pagination Jolpica
(`limit`, `offset`, `total`) est le seul élément réécrit.

Le détail (tours, relais, télémétrie) porte sur le Grand Prix d'Abu Dhabi 2026. Les fichiers de saison couvrent 2025 et
2026, pour les mêmes pilotes, afin de tester les historiques et les évolutions d'une année à l'autre.

Licence : CC BY-NC-SA 4.0. Sources : jolpica-f1 (https://github.com/jolpica/jolpica-f1) et OpenF1
(https://openf1.org).

Les autres tests utilisent de petites valeurs écrites dans le code. Elles sont **synthétiques** et ne décrivent aucune
séance réelle, sauf mention contraire dans le test.
