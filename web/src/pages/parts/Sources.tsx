import { Link } from 'react-router'
import { SITE } from '../../app/site'
import { providerName } from '../../charts/Figure'
import { DataTable } from '../../components/DataTable'
import { Section } from '../../components/ui'
import { useFile, useOptionalFile, useRelease } from '../../data/hooks'
import { MODE } from '../../data/mode'
import { date, MISSING, plural } from '../../utils/format'

const SHARED = 'CC BY-NC-SA 4.0'
/** Ce que chaque fournisseur apporte et à quelles conditions. Conditions relues le 29/12/2026 sur leurs pages. */
const PROVIDERS = [
  {
    id: 'f1db',
    name: 'F1DB',
    brings: 'Calendriers, engagés, résultats, qualifications, classements et passages aux stands, depuis 1950',
    licence: 'CC BY 4.0',
    terms: 'https://github.com/f1db/f1db/blob/main/LICENSE',
    isOpen: true,
  },
  {
    id: 'jolpica',
    name: 'Jolpica (jolpica-f1)',
    brings: 'Calendrier, engagés, résultats, qualifications, classements, arrêts',
    licence: SHARED,
    terms: 'https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md',
    isOpen: false,
  },
  {
    id: 'openf1',
    name: 'OpenF1',
    brings: 'Tours, secteurs, pneumatiques, météo, position et télémétrie échantillonnée',
    licence: SHARED,
    terms: 'https://openf1.org',
    isOpen: false,
  },
] as const

const OUTSIDE = 'Hors de ce site : mise en ligne non confirmée à ce jour'
/** Situation d'un fournisseur ici. `isShown` : au moins un fichier affiché en vient. */
function status({ isOpen }: (typeof PROVIDERS)[number], isShown: boolean): string {
  if (isShown && MODE === 'rehearsal') return 'Accord fictif, pour cet essai seulement'
  if (isShown && MODE === 'local') return 'Sur ce poste seulement : mise en ligne non confirmée à ce jour'
  if (isShown) return isOpen ? 'Affichées selon leur licence' : 'Affichées selon l’accord consigné dans le dépôt'
  return isOpen ? 'Hors de ce site : leur licence permet la mise en ligne' : OUTSIDE
}

/** Fournisseurs des données affichées, d'après la provenance des exports : version, licence et dernière collecte. */
function useDisplayed() {
  const { manifest } = useRelease()
  const index = useFile('seasons_index', 'seasons/index.json')
  const trends = useOptionalFile('trends', 'history/trends.json')
  const found = new Map<string, { resources: Set<string>; latest: string }>()
  for (const { provider, resource, collected_at } of [index, trends].flatMap(
    (file) => file?.provenance.sources ?? [],
  )) {
    const entry = found.get(provider) ?? { resources: new Set(), latest: '' }
    entry.resources.add(resource)
    if (collected_at > entry.latest) entry.latest = collected_at
    found.set(provider, entry)
  }
  return [...found].map(([id, entry]) => ({
    id,
    ...entry,
    source: manifest.sources?.find(({ provider }) => provider === id),
    licence: manifest.licence,
  }))
}

export function Sources() {
  const displayed = useDisplayed()
  const shown = new Set(displayed.map(({ id }) => id))
  const changes = [...new Set(displayed.flatMap(({ source }) => source?.changes ?? []))]
  const licences = [...new Set(displayed.map(({ source, licence }) => source?.licence ?? licence))]
  return (
    <Section
      title="Sources et méthodologie"
      id="sources"
      lead="Qui fournit les données, à quelles conditions, et ce que CORDE en fait."
    >
      <div className="stack">
        <DataTable
          caption="Fournisseurs des données affichées"
          rows={displayed}
          rowKey={(row) => row.id}
          columns={[
            {
              label: 'Fournisseur',
              value: ({ id, source }) =>
                source ? (
                  <a href={source.documentation} rel="noreferrer">
                    {providerName(id)}
                  </a>
                ) : (
                  providerName(id)
                ),
            },
            { label: 'Ressources lues', value: (row) => plural(row.resources.size, 'ressource') },
            {
              label: 'Version',
              value: ({ source }) =>
                source?.version && source.url ? (
                  <a href={source.url} rel="noreferrer">
                    {source.version}
                  </a>
                ) : (
                  (source?.version ?? MISSING)
                ),
            },
            { label: 'Dernière collecte', value: (row) => date(row.latest) },
            {
              label: 'Licence des données',
              value: ({ source, licence }) =>
                source ? (
                  <a href={source.licence_url} rel="noreferrer">
                    {source.licence}
                  </a>
                ) : (
                  licence
                ),
            },
          ]}
        />
        <DataTable
          caption="Sources réelles du moteur"
          rows={PROVIDERS}
          rowKey={(row) => row.id}
          columns={[
            { label: 'Fournisseur', value: (row) => row.name },
            { label: 'Données', value: (row) => row.brings },
            { label: 'Licence annoncée', value: (row) => row.licence },
            { label: 'Statut', value: (row) => status(row, shown.has(row.id)) },
            {
              label: 'Conditions',
              value: (row) => <a href={row.terms} rel="noreferrer">{`Lire celles de ${row.name.split(' ')[0]}`}</a>,
            },
          ]}
        />
        <dl className="legend-list">
          <div>
            <dt>Transformations</dt>
            <dd>
              Les réponses brutes sont conservées telles quelles, puis converties en tables, rapprochées d’une source à
              l’autre, contrôlées et exportées. Les noms, les unités et les identifiants sont harmonisés ; une valeur
              absente reste absente.
              {changes.length > 0 && (
                <ul className="steps">
                  {changes.map((change) => (
                    <li key={change}>{change}</li>
                  ))}
                </ul>
              )}
            </dd>
          </div>
          <div>
            <dt>Indicateurs calculés</dt>
            <dd>
              {shown.has('openf1') || MODE === 'demo'
                ? 'Rythme relatif, écarts, duels et tendances sont calculés par CORDE.'
                : 'Moyennes, écarts, duels et tendances sont calculés par CORDE.'}{' '}
              Ils n’engagent pas les fournisseurs. Leur définition figure dans{' '}
              <Link to="/methode#indicateurs">le dictionnaire</Link>.
            </dd>
          </div>
          <div>
            <dt>Limites des mesures</dt>
            <dd>
              {(shown.has('openf1') || MODE === 'demo') &&
                'La télémétrie réelle arrive environ quatre fois par seconde : elle ne vaut pas celle d’une écurie. '}
              Les fournisseurs ne garantissent ni l’exactitude ni la disponibilité de leurs données, et peuvent les
              corriger.
            </dd>
          </div>
          <div>
            <dt>Licence des données</dt>
            <dd>
              {MODE === 'demo'
                ? 'Le championnat fictif est dans le domaine public (CC0 1.0). Les données réelles, absentes d’ici, relèvent de CC BY 4.0 pour F1DB, et de CC BY-NC-SA 4.0 pour Jolpica et OpenF1.'
                : `${licences.join(' et ')}. Elle s’applique aussi aux exports tirés de ces données : ${
                    licences.some((licence) => licence.includes('NC'))
                      ? 'attribution, usage non commercial, partage à l’identique.'
                      : 'les réutiliser demande de citer la source, la licence et les modifications.'
                  }`}
            </dd>
          </div>
          <div>
            <dt>Licence du code</dt>
            <dd>
              Elle est distincte de celle des données. Le code se lit sur <a href={SITE.repository}>le dépôt</a>, sans
              licence de réutilisation à ce jour : le reprendre demande l’accord de son auteur.
            </dd>
          </div>
          <div>
            <dt>Projet indépendant et non officiel</dt>
            <dd>
              CORDE n’est ni affilié, ni approuvé par la Formule 1, la FIA, une écurie, F1DB, Jolpica ou OpenF1. Aucun
              logo officiel n’est utilisé.
            </dd>
          </div>
        </dl>
      </div>
    </Section>
  )
}
