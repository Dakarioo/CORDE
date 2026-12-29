# Droits de publication des données

**F1DB peut être publiée, à condition de la citer, de donner sa licence et de signaler les modifications. Jolpica et OpenF1 restent bloquées.** Le registre du dépôt l'exprime, et deux programmes indépendants le relisent.

Textes relus le 29 décembre 2026. Cette lecture est attentive, mais ce n'est pas un avis juridique.

## F1DB

| Question | Réponse | Fondement |
| --- | --- | --- |
| Quelle licence ? | CC BY 4.0, texte complet joint à chaque version | [LICENSE de la version v2026.23.0](https://github.com/f1db/f1db/blob/v2026.23.0/LICENSE), inchangé depuis le 8 novembre 2021 |
| Peut-on redistribuer et adapter ? | Oui, y compris dans un cadre commercial | Licence, section 2 |
| Des règles propres au projet s'ajoutent-elles ? | Non | « without additional project-specific restrictions », [mainteneur, 25 novembre 2026](https://github.com/f1db/f1db/discussions/187#discussioncomment-19889735) |
| Le mainteneur garantit-il les droits de tiers ? | Non | « We cannot provide assurances regarding underlying third-party rights », même réponse |
| D'où viennent les données ? | De sites, de livres, de magazines et de recherches manuelles | Même réponse |

La question posée au mainteneur portait sur un site public qui affiche des faits historiques : c'est l'usage de CORDE.

## Ce que la licence demande, et où CORDE le fait

| Condition | Dans les fichiers | Sur le site |
| --- | --- | --- |
| Citer la source, avec un lien | `attribution` et `url` | Méthode, Mentions |
| Indiquer la licence et son adresse | `licence` et `licence_url` | Méthode, Mentions |
| Signaler les modifications | `changes`, trois phrases | Méthode, section « Sources et méthodologie » |
| Ne pas laisser croire à une approbation | `disclaimer` du manifeste | Mention « non affilié, ni approuvé », F1DB comprise |

S'ajoutent, par choix : la version utilisée, la date de collecte et la distinction entre le code et les données.

## Registre

| Champ | Valeur pour F1DB |
| --- | --- |
| Catégories ouvertes | `results`, `statistics` |
| Nature de la preuve | `licence` |
| Référence | Texte de la version et réponse du mainteneur |
| Version du texte | Empreinte Git `4ea99c213c5c0c005ae4e80df8e52169d06896ec` |
| Justification, conditions, restrictions | Écrites en toutes lettres |
| Relu par | Analyse de la phase 05C, **à relire par le propriétaire avant la mise en ligne** |

Fichier : [sources.toml](../../../data-engine/config/sources.toml). Une preuve de type `licence` sans justification, sans restrictions ou sans empreinte du texte est refusée au chargement.

Les catégories `laps` et `telemetry` ne sont pas ouvertes : F1DB n'en contient pas, donc rien ne justifie de les autoriser.

## Deux contrôles indépendants

| Contrôle | Code | Refuse |
| --- | --- | --- |
| Moteur | Python, `config.py` et `public.py` | Source fermée, catégorie non couverte, licence modifiée, licences mêlées |
| Site | TypeScript, `rights.ts` et `inspect.ts` | Mêmes règles, relues dans le registre et dans chaque fichier construit |

L'autorisation d'une source ne donne aucun droit à une autre. Preuves :

| Essai | Résultat |
| --- | --- |
| Exports relabellisés « jolpica », puis construction du site | Refus : « statistics non autorisé par jolpica » |
| Mêmes exports relabellisés « openf1 » | Refus : « statistics non autorisé par openf1 » |
| Aucun export trié | Refus avant construction |
| Texte de licence de F1DB modifié d'un caractère | Refus par le moteur |
| Accord limité à `results` | Les statistiques restent dehors |

Les trois premiers essais sont dans l'intégration continue du site. Ils ont été exécutés le 29 décembre sur un clone du dépôt.

## Jolpica et OpenF1

| Source | Conditions relues | Changement depuis la phase 05B | Décision |
| --- | --- | --- | --- |
| Jolpica | [TERMS.md](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md) et [discussion 457](https://github.com/jolpica/jolpica-f1/discussions/457#discussioncomment-20546730) | Aucun | Bloquée |
| OpenF1 | [Site](https://openf1.org), questions fréquentes et licence | Aucun | Bloquée |

Les deux messages de demande ont été mis à jour, parce que le site ne dépend plus d'une réponse pour les résultats. **Aucun n'a été envoyé.** Ils sont dans [PROVIDER_PERMISSION_REQUESTS.md](../phase_05b/PROVIDER_PERMISSION_REQUESTS.md). Un accord partiel, par source et par catégorie, est prévu dans le registre. Une absence de réponse ne vaut pas accord.

## Ce qui est déjà public dans le dépôt

| Fichier | Contenu | Droit |
| --- | --- | --- |
| `data-engine/tests/fixtures/f1db/f1db-csv.tgz` | Extrait réel de F1DB, saisons 2025 et 2026, 51 ko | CC BY 4.0, source et réduction signalées dans le [README](../../../data-engine/tests/fixtures/README.md) |
| `data-engine/tests/fixtures/abu_dhabi_2026/` | 39 réponses réelles et réduites de Jolpica et d'OpenF1, depuis la phase 01 | Incertain : décision du propriétaire, déjà signalée en phase 05B |

## Risques qui restent

- Une licence accordée par F1DB ne couvre pas les droits éventuels de tiers sur les données d'origine. Le risque est réduit, pas nul.
- F1, FORMULA ONE et GRAND PRIX sont des marques. CORDE les emploie pour décrire, avec la mention « non officiel ».
- Aucun logo, aucune photo, aucune livrée réelle et aucun tracé de circuit de F1DB n'est repris.
