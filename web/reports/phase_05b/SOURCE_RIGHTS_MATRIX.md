# Droits sur les données

**Aucune des deux sources n'autorise clairement, à ce jour, la mise en ligne des fichiers de CORDE.** La licence affichée le permettrait sous conditions. Mais Jolpica demande publiquement de ne pas redistribuer ses données, et OpenF1 ne traite pas la question.

Conditions relues les 28 et 29 décembre 2026. Ce document est une lecture attentive des textes, pas un avis juridique.

## Comment lire les réponses

| Réponse | Sens |
| --- | --- |
| Autorisé | Un texte du fournisseur le dit |
| Interdit | Un texte du fournisseur l'exclut |
| Incertain | Aucun texte ne tranche, ou deux textes se contredisent. CORDE le traite comme interdit |

La gratuité d'une API n'est jamais comptée comme une autorisation.

## Jolpica

| Usage | Réponse | Fondement |
| --- | --- | --- |
| Consultation et conservation locales | Autorisé | « This is fine as long as you're not redistributing the data » [J2] |
| Usage éducatif | Autorisé s'il est non commercial | « freely available for non-commercial use » [J1] |
| Redistribution publique des données | Incertain | La licence CC BY-NC-SA 4.0 permet le partage non commercial [J1] ; le mainteneur demande de ne publier ni les données, ni une base qui en est tirée [J2] |
| Agrégations dérivées en ligne | Incertain, plutôt favorable | Interrogé sur les calculs dérivés, le mainteneur demande une ligne d'attribution [J2] ; il ne dit rien des fichiers téléchargeables |
| Visualisations en ligne | Incertain, usage courant | Des projets publics figurent dans la présentation du dépôt officiel, sans règle écrite |
| Portfolio professionnel | Incertain | Non traité. Un portfolio sert une recherche d'emploi, donc peut-être un avantage commercial |
| Usage commercial | Interdit sans accord | Contact prévu par les conditions ; revente interdite [J1] |
| Attribution | Obligatoire | Formule proposée : « Data provided by Jolpica API » avec le lien [J2] |
| Partage à l'identique | Obligatoire pour ce qui est adapté puis partagé | Licence [J1] |

Le mainteneur écrit aussi que le code d'un projet peut être publié, et que c'est encouragé, « as long as you don't publish our data, or your database compiled from our data » [J2]. La réponse visait un autre projet, mais elle décrit exactement le cas de CORDE.

## OpenF1

| Usage | Réponse | Fondement |
| --- | --- | --- |
| Consultation et conservation locales | Autorisé | Offre gratuite « Personal use » [O1] |
| Usage éducatif | Autorisé | « educational purposes, personal learning projects, research, and non-commercial fan engagement » [O1] |
| Redistribution publique des données | Incertain | La licence la permet sans but commercial [O2] ; l'offre gratuite est décrite comme un usage personnel [O1] |
| Agrégations dérivées en ligne | Incertain, plutôt favorable | Compatibles avec la licence ; aucun texte propre à ce cas |
| Visualisations en ligne | Incertain, usage courant | Le mainteneur commente favorablement plusieurs sites publics dans les discussions ; ce n'est pas une autorisation écrite |
| Portfolio professionnel | Incertain | « For other use cases, please contact us » [O1] |
| Usage commercial | Interdit sans accord | « solely for non-commercial analysis and fan engagement » [O1] |
| Attribution | Obligatoire selon la licence | La page d'aide la dit facultative [O1], la licence l'exige [O2]. CORDE cite toujours OpenF1 |
| Partage à l'identique | Obligatoire pour ce qui est adapté puis partagé | Licence [O2] |
| Données en direct | Réservées aux abonnés | De 30 minutes avant à 30 minutes après une séance [O1]. CORDE attend quatre heures |

## Par catégorie d'export

| Catégorie | Accord nécessaire | Demande la plus délicate |
| --- | --- | --- |
| Résultats | Jolpica ; OpenF1 aussi pour les fichiers de Grand Prix | Jolpica : ce sont ses données, à peine transformées |
| Statistiques | Jolpica ; OpenF1 aussi dès qu'un rythme ou un relais entre dans le calcul | Aucune : la plus facile à défendre |
| Tours | Les deux | OpenF1 : chaque temps au tour est repris |
| Télémétrie | OpenF1, plus Jolpica pour les fichiers qui citent les résultats | OpenF1 : mesures échantillonnées, 901 tours |
| Définitions | Aucun | Textes de CORDE |

Avec l'accord de Jolpica seul, CORDE pourrait publier 60 fichiers : classements, résultats de saison, duels, écuries et circuits, sans aucun calcul issu d'OpenF1.

## Droits que les fournisseurs ne peuvent pas donner

| Sujet | Constat | Position de CORDE |
| --- | --- | --- |
| Données de la Formule 1 | OpenF1 « does not claim ownership of Formula 1 data » [O1]. Jolpica dit n'avoir aucun lien avec la F1 ou la FIA et compiler des faits [J2] | Un accord des deux fournisseurs réduit le risque sans l'éteindre |
| Marques | F1, FORMULA ONE et GRAND PRIX sont des marques de Formula One Licensing B.V. | Noms employés pour décrire, mention « non officiel » sur le site |
| Logos et photos | Pages officielles de règles d'usage introuvables lors de la vérification (erreur 404) | Aucun logo, aucune photo, aucune livrée réelle |

## Le code et les données ont deux régimes

| Élément | Régime |
| --- | --- |
| Données réelles et exports dérivés | CC BY-NC-SA 4.0, héritée des fournisseurs |
| Championnat de démonstration | CC0 1.0 |
| Code, textes, modèle 3D | Aucune licence de réutilisation dans le dépôt : tous droits réservés par défaut |

Choisir une licence pour le code revient au propriétaire. Elle ne devra pas s'étendre aux données.

## Sources

| Repère | Document |
| --- | --- |
| J1 | [Conditions de Jolpica](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md), mises à jour le 5 décembre 2026 |
| J2 | [Discussion 457](https://github.com/jolpica/jolpica-f1/discussions/457#discussioncomment-20546730), réponse du mainteneur, 19 décembre 2026 |
| O1 | [Site d'OpenF1](https://openf1.org), page d'accueil et questions fréquentes |
| O2 | [Licence du dépôt OpenF1](https://github.com/br-g/openf1/blob/main/LICENSE) |

Autres pages lues : [discussion 383](https://github.com/jolpica/jolpica-f1/discussions/383) sur l'usage commercial, [412](https://github.com/jolpica/jolpica-f1/discussions/412) et [453](https://github.com/jolpica/jolpica-f1/discussions/453) sur les quotas, [texte de la licence CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode).

## Une piste de repli

[F1DB](https://github.com/f1db/f1db) diffuse des résultats historiques sous licence CC BY 4.0, qui autorise la redistribution. Cette base pourrait remplacer Jolpica pour les résultats si l'accord était refusé. Elle ne remplacerait pas OpenF1 pour la télémétrie. Cette piste a été suivie en phase 05C : voir [les droits par source](../phase_05c/PUBLIC_DATA_RIGHTS.md).
