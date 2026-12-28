# Phase 04 : audit de départ

Audit mené le 28 décembre 2026, avant d'écrire la première ligne du site. Il décrit ce que le dépôt contenait, ce qui pouvait être repris et les décisions qui en découlent.

## État du dépôt

| Élément | Constat |
| --- | --- |
| Branche | `main`, à jour avec `origin/main`, dernier commit `364b898` |
| Dossiers | `identite/`, `data-engine/`, aucun `web/` |
| Workflows | Six, tous consacrés aux données ; collecte programmée et mise en ligne désactivées par défaut |
| GitHub Pages | Inactif, et laissé inactif |
| Prototype existant | `identite/identity-lab` : laboratoire de choix, pas une application |

Le laboratoire d'identité sert à comparer six directions. Ses données sont saisies dans le code. Il n'a donc pas été transformé en site : l'application est neuve, et reprend de lui la direction validée.

## Chiffres de la Phase 03, vérifiés

La spécification demandait de contrôler ces valeurs avant de les utiliser.

| Affirmation | Source relue | Résultat |
| --- | --- | --- |
| 93 Grands Prix chargés, 91 validés | `seasons/index.json` de la publication locale : 22 + 23 + 23 + 23 publiés | Confirmé |
| 35 indicateurs | `metrics.json` | Confirmé |
| 11 analyses | Registre du moteur | Confirmé |
| Contrat 1.2.0, moteur 0.3.0 | `manifest.json` | Confirmé |
| 374 tests | Suite relancée en fin de phase | 374 réussis |

La publication locale contient 2 048 fichiers décrits par le manifeste, soit 39 Mo. Elle couvre 90 séances de qualifications avec télémétrie et une seule séance de course.

## Identité

La direction retenue est « D, Ligne Pure ». Ses valeurs se lisent dans `direction.json` et `pure.css`. Tout le nécessaire existait : quatre couleurs, deux polices, un monogramme, une monoplace C-01 et des principes de mise en page.

Trois éléments manquaient. Chacun a reçu une hypothèse, écrite ici.

| Manque | Hypothèse retenue |
| --- | --- |
| Couleurs de graphiques | Bleu de la marque pour le premier sujet, gris pointillé pour le second, aluminium pour le contexte. Aucune teinte ajoutée |
| Couleurs des gommes | Une rampe du même bleu, du tendre au dur, avec la lettre imprimée. Le rouge et le jaune d'usage sortiraient de la palette |
| Modèle 3D assez découpé pour une décomposition | Nouvelle découpe calculée depuis le script Blender d'origine, lu sans être modifié |

## Contrats de données

Les 26 schémas JSON de `data-engine/contracts/v1` décrivent tous les exports. Ils suffisent : aucun export n'a été ajouté, aucun fichier Python du moteur n'a été changé. Les types TypeScript en sont tirés par script.

## Droits

`config/sources.toml` déclare `public_redistribution = false` pour les deux fournisseurs. Aucune donnée réelle ne peut donc être mise en ligne, ni ajoutée au dépôt, qui est public. Cette contrainte a fixé l'architecture : deux modes séparés, avec un championnat fictif pour la version publique.

## Compétences disponibles

Les compétences installées ont été inventoriées. Quatre ont servi : architecture 3D pour le web, animation, géométrie 3D et visualisation de données. Une cinquième, dédiée à la sécurité et à la conformité, a été consultée. Aucune compétence nommée « identity-lab » n'existe : c'est un dossier du projet. Le travail a été mené par un seul agent.

## Risques relevés au départ

| Risque | Réponse |
| --- | --- |
| Publier par erreur des données réelles | Quatre barrières, décrites dans [DATA_INTEGRATION_REPORT.md](DATA_INTEGRATION_REPORT.md) |
| Une 3D trop lourde | Chargée après le texte, avec un budget contrôlé à chaque envoi |
| Recalculer autrement que le moteur | Tests de concordance sur données fictives et réelles |
| Un défilement qui prend la main | Aucun détournement : la page défile normalement |
