# Demandes d'autorisation aux fournisseurs

Deux messages prêts à l'envoi, en anglais. **Aucun n'a été envoyé.** L'envoi revient au propriétaire du dépôt, sous son nom.

Relus en phase 05C, le 29 décembre 2026 : conditions et contacts inchangés. Le texte tient compte de F1DB, qui permet désormais au site de se passer d'une réponse pour les résultats.

| Fournisseur | Voie conseillée | Pourquoi |
| --- | --- | --- |
| Jolpica | [Nouvelle discussion GitHub](https://github.com/jolpica/jolpica-f1/discussions), ou l'adresse de contact des [conditions](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md) | Le mainteneur y répond, et une réponse publique se cite facilement comme preuve |
| OpenF1 | [Formulaire de contact](https://openf1.org/contact) ou [discussions GitHub](https://github.com/br-g/openf1/discussions) | Le site demande d'écrire pour tout usage hors de sa liste |

## Avant d'envoyer

- Relire chaque message : il vous engage.
- Confirmer le caractère non commercial : ni publicité, ni vente, ni don demandé sur le site.
- Décider si l'usage dans un portfolio est mentionné. C'est conseillé : un accord obtenu sans le dire ne couvrirait pas cet usage.

## Message pour Jolpica

Objet : `Permission request: publishing derived JSON files on a free, non-commercial website (CORDE)`

```text
Hello,

Thank you for maintaining jolpica-f1. I am building CORDE, a free and unofficial motorsport data
project: a Python engine collects and checks race data, and a static website shows the analyses.
The site currently runs on a fully simulated championship, because I do not want to publish your
data without a clear answer.

I read your terms (CC BY-NC-SA 4.0) and your answer in discussion #457, where you ask people not to
publish your data or a database compiled from it. A static website has to serve its data as JSON
files, so anyone could download them. That is why I am asking first. Season results can now come
from F1DB (CC BY 4.0), so the site does not depend on your answer, but the race pages would.

What I would like to publish, for the 2023 season onwards:
1. Calendar, race results, qualifying results and standings, reformatted (about 10 files today).
2. Statistics computed from them: head-to-heads, averages, trends, driver, team and circuit pages
   (about 50 files, 1 MB in total with point 1).
3. Race pages where your results are combined with OpenF1 lap data, if OpenF1 also agrees.

What I would not publish: raw API responses, a database, an API, or a bulk download.

How it would be used:
- free access, no ads, no sales, no accounts, no tracking;
- "Data provided by Jolpica API (https://github.com/jolpica/jolpica-f1)" and the licence shown on the
  site and inside every file;
- derived files shared under CC BY-NC-SA 4.0;
- the project is also part of my personal portfolio, which I may show to employers;
- cached requests, at most 18 per minute and 400 per hour, about 20 per day outside race weekends.

My questions:
1. May I publish the files in point 1? If not, would point 2 alone be acceptable?
2. Is point 3 acceptable to you?
3. Do you consider a personal portfolio as non-commercial use?
4. My public repository has contained 20 shortened API responses since December 2026, used only as
   automated test fixtures, with their source and licence. May they stay, or should I replace them?
5. Is there anything you would like me to change in the attribution or in the way I use the API?

If the answer is no, the site will simply do without your data. I would like to quote your reply in
the project documentation as the record of this permission.

Repository: https://github.com/Dakarioo/CORDE
Website: https://dakarioo.github.io/CORDE/

Thank you for your time,
CAVORY--DUPUIS
```

## Message pour OpenF1

Objet : `Permission request: publishing derived JSON files on a free, non-commercial website (CORDE)`

```text
Hello,

Thank you for OpenF1. I am building CORDE, a free and unofficial motorsport data project: a Python
engine collects and checks race data, and a static website shows the analyses. The site currently
runs on a fully simulated championship, because I do not want to publish your data without a clear
answer.

Your website describes the free tier as "personal use" and OpenF1 as intended for education, research
and non-commercial fan engagement, under CC BY-NC-SA 4.0. A static website has to serve its data as
JSON files, so anyone could download them. I would like to confirm that this is acceptable.

What I would like to publish, for the 2023 season onwards, always after the sessions:
1. Statistics: relative race pace, tyre stints and pit stop counts per season.
2. Lap data per Grand Prix: lap times, sectors, tyres, stints, race pace (about 640 files, 18 MB).
3. Telemetry of selected laps: speed, throttle, brake, gear, RPM and position for the best qualifying
   lap of the ten fastest drivers, reduced to fewer points (about 1,080 files, 12 MB).

What I would not publish: raw API responses, full-session telemetry, live data, team radio, driver
photos, an API, or a bulk download.

How it would be used:
- free access, no ads, no sales, no accounts, no tracking;
- OpenF1 and its licence credited on the site and inside every file;
- derived files shared under CC BY-NC-SA 4.0;
- the project is also part of my personal portfolio, which I may show to employers;
- cached requests, at most 25 per minute, about 33 per Grand Prix, collected once.

My questions:
1. May I publish points 1, 2 and 3? If not all of them, which ones?
2. Do you consider a personal portfolio as non-commercial use?
3. My public repository has contained 19 shortened API responses since December 2026, used only as
   automated test fixtures, with their source and licence. May they stay, or should I replace them?
4. Is there any other condition you would like me to follow?

If the answer is no, the site will simply do without your data. I would like to quote your reply in
the project documentation as the record of this permission.

Repository: https://github.com/Dakarioo/CORDE
Website: https://dakarioo.github.io/CORDE/

Thank you for your time,
CAVORY--DUPUIS
```

## Traduire la réponse en réglage

| Réponse | Catégories à consigner | Effet sur le site |
| --- | --- | --- |
| Jolpica accepte 1 et 2, OpenF1 ne répond pas | Jolpica : `results`, `statistics` | 60 fichiers : classements, duels, saisons, circuits |
| Jolpica accepte 2 seulement | Jolpica : `statistics` | Insuffisant : sans calendrier ni résultats, la plupart des pages seraient vides. Rester en démonstration |
| Les deux acceptent tout | Les quatre catégories pour chaque source | 2 048 fichiers, site complet |
| OpenF1 refuse la télémétrie | OpenF1 : `results`, `statistics`, `laps` ; Jolpica : les quatre | 967 fichiers, page Télémétrie annoncée comme non autorisée |
| Jolpica refuse | Aucune | Aucun : les résultats viennent de F1DB |
| Silence, réponse vague ou réponse d'un tiers | Aucune | Aucun. Relancer une fois, sans insister |

Une réponse d'un autre utilisateur ne vaut rien : vérifier qu'elle vient du mainteneur.

## Consigner la preuve

La marche à suivre est décrite dans [REAL_DATA_INTEGRATION.md](REAL_DATA_INTEGRATION.md#passer-aux-données-réelles). Garder une copie du message complet hors du dépôt. Ne pas publier une correspondance privée sans l'accord de son auteur : citer sa date et son objet suffit.
