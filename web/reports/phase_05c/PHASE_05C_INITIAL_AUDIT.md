# Audit de départ de la phase 05C

**Au départ, aucune donnée réelle ne pouvait être mise en ligne, et la cause était unique : chaque fichier publiable dépendait de Jolpica.** Le calendrier et les identités en venaient, donc même un accord d'OpenF1 n'aurait rien ouvert. Le moteur, le site et la chaîne de publication, eux, étaient prêts.

Audit fait le 29 décembre 2026 sur le commit `8a28881`, avant toute modification.

## État constaté

| Élément | Constat |
| --- | --- |
| Dépôt `Dakarioo/CORDE` | Public, branche `main`, identique à la copie locale |
| Site public | En ligne, en démonstration ; `data/v1/manifest.json` répond 404 |
| Variables `CORDE_PAGES` et `CORDE_SCHEDULE` | Absentes |
| Releases du dépôt | Aucune |
| Tests relancés avant de commencer | 406 pour le moteur, 192 unitaires et 302 en navigateur pour le site |
| Données locales | 93 Grands Prix chargés de 2023 à 2026, 91 validés |
| Contrat des exports | Version 1.2.0 |

La répétition complète de la bascule, faite en phase 05B, n'a pas été rejouée à ce stade.

## Rôle de chaque verrou

Les verrous ont été lus avant d'être touchés. Aucun n'a été retiré pendant la phase.

| Verrou | Où | Rôle | Suite donnée |
| --- | --- | --- | --- |
| Interrupteur et preuve par source | `sources.toml`, lu par `config.py` | Le moteur ne trie que les fichiers dont toutes les sources sont autorisées | Conservé, preuve de licence rendue plus exigeante |
| Seconde lecture du registre | `web/vite-plugins/rights.ts` | Le site refuse de se construire sans droits, avec son propre code | Conservé, F1DB ajoutée comme source de résultats |
| Contrôle fichier par fichier | `web/vite-plugins/inspect.ts` | Refuse un fichier inattendu, sans licence, ou d'une source fermée | Conservé, liste de noms réels étendue à 2010 |
| Variable `CORDE_PAGES` | Workflows | Sépare « autorisé » de « mis en ligne » | Conservée, toujours absente |
| Deux tests « rien n'est autorisé » | `test_rights.py`, `rights.test.ts` | Obligent à relire le registre quand il change | Réécrits : seule F1DB est ouverte, et seulement pour deux catégories |

## Carte des dépendances à Jolpica

```mermaid
flowchart LR
    J[Jolpica] --> R[Résultats<br>et qualifications]
    J --> C[Calendrier]
    J --> I[Identités]
    J --> T[Tours et arrêts<br>de contrôle]
    C --> X[Tous les fichiers<br>de saison]
    R --> X
    I --> X
    I --> Y[Tous les fichiers<br>de Grand Prix]
    R --> Y
    T --> Y
    O[OpenF1] --> Y
```

| Composant | Ce qui vient de Jolpica | Remplaçable par F1DB |
| --- | --- | --- |
| `connectors/jolpica.py`, `models/raw.py` | Requêtes et contrôle des réponses | Oui, par un connecteur distinct |
| `ingestion/event.py`, données de saison | Calendrier, engagés, classements, résultats, sprints, qualifications | Oui |
| `ingestion/event.py`, données de Grand Prix | Résultat officiel, tours et arrêts de contrôle | Résultat et arrêts oui, tours non |
| `transformations/identity.py` | Clés d'origine des identifiants internes | Oui, avec une table de correspondance |
| `transformations/merged_laps.py` | Rétablit les tours confondus par OpenF1 | Non |
| `quality/checks.py`, tours confirmés | Second avis sur les temps d'OpenF1 | Non |
| Gold, tables de saison | Victoires, podiums, moyennes, duels, circuits, tendances | Oui |
| Gold, rythme, relais, télémétrie | Rattachement au pilote et au résultat | Non, faute de tours |
| Exports `results` et `statistics` | 60 fichiers, sans mesure d'OpenF1 | Oui, avec des colonnes vides pour le rythme |
| Exports détaillés de Grand Prix | 1 988 fichiers, qui mêlent les deux sources | Non |
| Site | Libellés et attributions seulement | Sans objet : il lit les contrats de CORDE |

Conclusion de la carte : F1DB peut remplacer Jolpica pour tout ce qui se lit à l'échelle d'une saison ou d'un résultat. Elle ne remplace rien de ce qui se mesure au tour.

## Compétences utilisées

Inventaire fait sur le poste. Seules les compétences utiles ont été chargées.

| Compétence installée | Usage |
| --- | --- |
| `reportwriter-pro` | Rédaction et contrôle de ces rapports |

Le développement, les tests et la lecture des licences ont été menés sans compétence dédiée. D'autres sont installées et proches du sujet, comme `web-security-compliance-guardian` ou `mattpocock-skills`. Elles n'ont pas servi.

## Choix qui en découle

Deux voies existaient : brancher F1DB au milieu de la chaîne actuelle, ou lui donner la sienne.

| Voie | Avantage | Défaut |
| --- | --- | --- |
| Remplacer Jolpica dans la chaîne actuelle | Un seul jeu de tables | Les fichiers mêleraient CC BY et CC BY-NC-SA ; 91 Grands Prix validés à refaire |
| Chaîne historique séparée | Aucun mélange possible, analyses avancées intactes | Une donnée de saison existe en deux exemplaires sur le poste |

La seconde a été retenue. Elle réutilise le code des tables Silver et Gold, sans partager aucun fichier : ce n'est pas un second moteur.
