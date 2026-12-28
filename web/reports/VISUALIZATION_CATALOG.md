# Catalogue des visualisations

Le site compte 26 définitions de graphiques, construites avec huit formes dessinées pour CORDE. Les calculs d'échelle viennent de D3, le dessin est en SVG.

## Le cadre commun

Un graphique ne peut pas être ajouté sans titre, unité, périmètre, source, méthode et tableau : ces champs sont obligatoires dans le code. Le lecteur dispose toujours de deux volets.

- « Méthode » explique le calcul et cite les définitions du dictionnaire du moteur.
- « Tableau » donne les mêmes valeurs en texte, lisibles au clavier et par un lecteur d'écran.

Un test ouvre toutes les pages et vérifie ces éléments sur chaque graphique.

## Les formes

| Forme | Lecture | Règle propre |
| --- | --- | --- |
| Courbe | Évolution, tour ou saison | Une valeur absente coupe la ligne |
| Barres | Classement | Seul le premier est bleu ; le nom mène à la fiche |
| Histogramme | Répartition | Effectifs entiers |
| Intervalles | Estimation et intervalle à 95 % | Point plein seulement si l'intervalle exclut zéro |
| Écarts signés | Gain ou perte | Une comparaison impossible porte une croix, jamais un zéro |
| Dispersion | Un point par tour | Médiane et moitié centrale marquées |
| Relais | Course entière d'un pilote | Lettre de la gomme imprimée dans le relais |
| Grille de secteurs | Écart au meilleur | Teinte plafonnée pour garder le texte lisible |

La carte du circuit complète l'ensemble. Elle place les deux voitures à la même position que le curseur.

## Inventaire

| Page | Graphiques | Question |
| --- | --- | --- |
| Paddock | Classement des pilotes, classement des écuries, deux courses aux points | Qui mène, et depuis quand ? |
| Pilotes | Points, écart en qualifications ou arrivée moyenne | Comment se situent-ils ? |
| Fiche pilote | Course après course, répartition des arrivées, face aux coéquipiers, évolution | Est-ce régulier ? |
| Duel | Places en qualifications et en course, écarts de temps à la demande | Qui passe devant, et de combien ? |
| Écuries | Part des points, course aux points, duels internes | D'où viennent les points ? |
| Fiche écurie | Évolution au choix, points par pilote, duel interne | Qui les marque ? |
| Grand Prix | Places gagnées, écart par phase, rythme, tour par tour, coéquipiers, secteurs, circuit | Que s'est-il passé ? |
| Télémétrie | Cinq canaux superposés, écart estimé | Où se fait la différence ? |
| Stratégies | Relais, rythme par gomme, rythme pendant les relais, places face à l'attendu | Qu'ont-ils choisi ? |
| Histoire | Dix mesures au choix, cinq pour les pilotes et cinq pour les écuries | Qui progresse ? |

## Interactions

| Geste | Effet |
| --- | --- |
| Survol, toucher ou flèches du clavier | Valeurs au point choisi, dans tous les canaux à la fois |
| Choix de deux sujets | Enregistré dans l'adresse, donc partageable |
| Lien depuis une barre, un point ou un duel | Ouvre la fiche ou la course correspondante |
| Lecture du tour | Déplace les deux voitures sur le circuit |

## Rigueur

- Un écart entre deux tours est nommé « estimé » partout, avec sa bande et sa valeur chiffrée.
- Quand l'écart est inférieur à l'incertitude, le site écrit « Dans l'incertitude » au lieu de désigner un pilote devant.
- La page Stratégies décrit des associations. Elle rappelle qu'un nombre d'arrêts n'explique pas à lui seul un résultat.
- Les points d'une écurie ne sont jamais présentés comme une mesure de sa voiture.
- Les moyennes par nombre d'arrêts portent leur effectif, et chaque duel son score.

## Couleurs

Les couleurs ont été contrôlées par un validateur.

| Paire ou rampe | Résultat |
| --- | --- |
| Bleu plein et gris pointillé | Séparation suffisante pour les daltonismes (ΔE 14,3) et contraste suffisant. Le gris manque de saturation, ce qui est voulu : le pointillé porte aussi l'information |
| Rampe des gommes | Séparation suffisante (ΔE 18,3). Elle échoue aux critères d'une palette de catégories, car c'est une échelle ordonnée, du clair au foncé |

La teinte la plus claire de la rampe n'a qu'un contraste de 1,97 sur le blanc. C'est pourquoi la lettre de la gomme est imprimée en foncé dans chaque relais, et reprise dans le tableau.
