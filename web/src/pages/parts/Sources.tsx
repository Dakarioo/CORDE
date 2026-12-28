import { Link } from 'react-router'
import { SITE } from '../../app/site'
import { providerName } from '../../charts/Figure'
import { DataTable } from '../../components/DataTable'
import { Section } from '../../components/ui'
import { useFile, useOptionalFile, useRelease } from '../../data/hooks'
import { MODE, WITHHELD } from '../../data/mode'
import { date, plural } from '../../utils/format'

/** Ce que chaque fournisseur apporte et à quelles conditions. Conditions relues le 28/12/2026 sur leurs pages. */
const PROVIDERS = [
  {
    id: 'jolpica',
    name: 'Jolpica (jolpica-f1)',
    brings: 'Calendrier, engagés, résultats, qualifications, classements, arrêts',
    terms: 'https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md',
  },
  {
    id: 'openf1',
    name: 'OpenF1',
    brings: 'Tours, secteurs, pneumatiques, météo, position et télémétrie échantillonnée',
    terms: 'https://openf1.org',
  },
] as const

const STATUS = {
  demo: 'Hors de ce site : mise en ligne non confirmée à ce jour',
  local: 'Sur ce poste seulement : mise en ligne non confirmée à ce jour',
  published: 'Affichées selon l’accord consigné dans le dépôt',
  rehearsal: 'Accord fictif, pour cet essai seulement',
} as const

/** Fournisseurs des données affichées, avec la dernière collecte de chacun, d'après la provenance des exports. */
function Displayed() {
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
  return (
    <DataTable
      caption="Fournisseurs des données affichées"
      rows={[...found].map(([id, entry]) => ({ id, ...entry }))}
      rowKey={(row) => row.id}
      columns={[
        { label: 'Fournisseur', value: (row) => providerName(row.id) },
        { label: 'Ressources lues', value: (row) => plural(row.resources.size, 'ressource') },
        { label: 'Dernière collecte', value: (row) => date(row.latest) },
        { label: 'Licence des données', value: () => manifest.licence },
      ]}
    />
  )
}

export function Sources() {
  return (
    <Section
      title="Sources et méthodologie"
      id="sources"
      lead="Qui fournit les données, à quelles conditions, et ce que CORDE en fait."
    >
      <div className="stack">
        <Displayed />
        <DataTable
          caption="Sources réelles du moteur"
          rows={PROVIDERS}
          rowKey={(row) => row.id}
          columns={[
            { label: 'Fournisseur', value: (row) => row.name },
            { label: 'Données', value: (row) => row.brings },
            { label: 'Licence annoncée', value: () => 'CC BY-NC-SA 4.0' },
            {
              label: 'Statut',
              value: (row) => (row.id === 'openf1' && WITHHELD.has('lap_trace') ? STATUS.demo : STATUS[MODE]),
            },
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
            </dd>
          </div>
          <div>
            <dt>Indicateurs calculés</dt>
            <dd>
              Rythme relatif, écarts, duels et tendances sont calculés par CORDE. Ils n’engagent pas les fournisseurs.
              Leur définition figure dans <Link to="/methode#indicateurs">le dictionnaire</Link>.
            </dd>
          </div>
          <div>
            <dt>Limites des mesures</dt>
            <dd>
              La télémétrie réelle arrive environ quatre fois par seconde : elle ne vaut pas celle d’une écurie. Les
              fournisseurs ne garantissent ni l’exactitude ni la disponibilité de leurs données, et peuvent les
              corriger.
            </dd>
          </div>
          <div>
            <dt>Licence des données</dt>
            <dd>
              {MODE === 'demo'
                ? 'Le championnat fictif est dans le domaine public (CC0 1.0). Les données réelles, absentes d’ici, relèvent de CC BY-NC-SA 4.0 : attribution, usage non commercial, partage à l’identique.'
                : 'CC BY-NC-SA 4.0 : attribution, usage non commercial, partage à l’identique. Elle s’applique aussi aux exports tirés de ces données.'}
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
              CORDE n’est ni affilié, ni approuvé par la Formule 1, la FIA, une écurie, Jolpica ou OpenF1. Aucun logo
              officiel n’est utilisé.
            </dd>
          </div>
        </dl>
      </div>
    </Section>
  )
}
