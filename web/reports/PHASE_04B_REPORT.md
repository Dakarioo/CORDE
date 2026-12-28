# Phase 04B : pages d'analyse et visualisation

Les sept univers demandés fonctionnent, avec des données de démonstration en public et les exports réels sur le poste. Aucune page n'est un simple emplacement réservé.

## Pages

| Page | Contenu principal |
| --- | --- |
| Accueil et Paddock | Récit 3D, état du championnat, dernière course, classements, course aux points, calendrier |
| Pilotes | Classement selon trois mesures, recherche, bilan de saison ou de période |
| Fiche pilote et duel | Résultats, régularité, coéquipiers, évolution ; deux pilotes comparés course par course |
| Écuries | Part des points, fiabilité, duels internes, fiche par écurie |
| Grands Prix | Saison ou circuit ; six vues par course |
| Laboratoire de télémétrie | Cinq canaux synchronisés, écart estimé, secteurs, freinages, carte et lecture du tour |
| Stratégies | Relais, gommes, rythme pendant les relais, places face à l'attendu |
| Histoire et tendances | Dix mesures sur toutes les saisons |
| Méthode | Provenance, limites et dictionnaire des 35 indicateurs |

## Règles de rigueur appliquées

| Demande de la spécification | Réponse |
| --- | --- |
| Données manquantes jamais montrées comme des zéros | Mention « n. d. », croix ou ligne coupée ; testé |
| Trous de télémétrie visibles | Zone grisée, courbe interrompue |
| Écart progressif jamais présenté comme exact | Titre « estimé », bande, valeur chiffrée et limite due à l'allègement des tracés |
| Avertissements du moteur | Repris sous les graphiques, avec les noms à la place des identifiants |
| Tour incohérent | Écart progressif refusé, secteurs conservés |
| Stratégies décrites, sans cause affirmée | Rappel en tête de page |
| Pas de télémétrie inventée | Une séance sans tour l'annonce et propose d'en choisir une autre |

## Critères d'acceptation

| Critère | Résultat | Preuve |
| --- | --- | --- |
| Pages navigables et réelles | Atteint | 20 adresses rendues par les tests unitaires, 23 dans Chrome |
| Contrats réels lus et validés | Atteint | 26 schémas, tous les fichiers contrôlés |
| Résultats identiques au moteur | Atteint | [Concordance](DATA_INTEGRATION_REPORT.md) |
| Curseurs synchronisés | Atteint | Cinq canaux, à la souris et au clavier |
| Erreurs et absences gérées | Atteint | Panne, fichier abîmé, version inconnue, séance absente |
| Accessibilité automatique | Atteint | Aucun défaut relevé par axe |
| Données réelles hors du dépôt | Atteint | Quatre barrières et leurs tests |

## Défauts trouvés et corrigés

| Défaut | Effet pour le visiteur |
| --- | --- |
| Lettres perdues dans la recherche | « elise » tapé vite devenait « ee » |
| Liste de choix en retard | L'ancien choix restait affiché une fraction de seconde |
| Limite des tracés allégés peu visible | Elle n'apparaissait que dans le volet « Méthode » |
| Infobulles sur les courbes de télémétrie | Elles masquaient la zone étudiée |
| Page sans titre en cas de panne totale | Navigation difficile au lecteur d'écran |

## Limites

- Les intervalles de confiance d'un duel n'existent que pour les coéquipiers, seuls calculés par le moteur. Les autres paires affichent un score et une médiane, sans intervalle.
- Dans les données réelles, la télémétrie de course n'existe que pour une séance : elle dépend de tours demandés au moteur.
- La création d'une analyse nouvelle depuis le site reste impossible, puisque le navigateur n'exécute pas le moteur.
