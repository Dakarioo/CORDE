import { Info, Table2 } from 'lucide-react'
import { Suspense, use, useId, useState, type ReactNode } from 'react'
import { DataTable, type Column } from '../components/DataTable'
import { HeadingLevel, Notice } from '../components/ui'
import { useFile } from '../data/hooks'
import type { Provenance } from '../types/contracts'
import { date } from '../utils/format'

export type Swatch = 'a' | 'b' | 'context' | 'soft' | 'medium' | 'hard' | 'intermediate' | 'wet' | 'unknown' | 'band' | 'gap' | 'c' // prettier-ignore
export interface LegendItem {
  readonly swatch: Swatch
  readonly label: ReactNode
}
export interface FigureTable<Row> {
  readonly columns: readonly Column<Row>[]
  readonly rows: readonly Row[]
}
interface Props<Row> {
  title: string
  /** Unité lue sur l'axe ou dans les barres. */
  unit: string
  /** Ce que couvrent les données : saison, course, effectif. */
  scope: ReactNode
  source: Provenance
  /** Comment lire et calculer. Les définitions du dictionnaire du moteur s'y ajoutent par `metrics`. */
  method: ReactNode
  metrics?: readonly string[]
  legend?: readonly LegendItem[]
  warnings?: readonly ReactNode[]
  /** Mêmes valeurs sous forme de tableau : lecture au clavier, au lecteur d'écran, ou simplement plus précise. */
  table: FigureTable<Row>
  aside?: ReactNode
  children: ReactNode
}

const PROVIDERS: Record<string, string> = {
  demo: 'Simulation CORDE',
  f1db: 'F1DB',
  jolpica: 'Jolpica',
  openf1: 'OpenF1',
}
export const providerName = (id: string) => PROVIDERS[id] ?? id

export function sourceLabel({ sources }: Provenance): string {
  const names = [...new Set(sources.map(({ provider }) => providerName(provider)))].join(', ')
  const latest = sources.map(({ collected_at }) => collected_at).sort().at(-1) // prettier-ignore
  return latest ? `${names}, données du ${date(latest)}` : names
}

function Definitions({ ids }: { ids: readonly string[] }) {
  const { metrics } = useFile('metrics', 'metrics.json')
  return metrics
    .filter(({ id }) => ids.includes(id))
    .map((metric) => (
      <div key={metric.id}>
        <dt>{metric.title}</dt>
        <dd>
          {metric.definition} {metric.exclusions && <>Exclusions : {metric.exclusions} </>}
          {metric.limits && <>Limites : {metric.limits}</>}
        </dd>
      </div>
    ))
}

/** Cadre commun à tous les graphiques. Les champs obligatoires empêchent d'en publier un sans unité, source ou méthode. */
export function Figure<Row>(props: Props<Row>) {
  const [open, setOpen] = useState<'method' | 'table' | null>(null)
  const id = useId()
  const Title = `h${use(HeadingLevel)}` as const
  const toggle = (panel: 'method' | 'table') => setOpen(open === panel ? null : panel)
  return (
    <figure className="figure" aria-labelledby={`${id}-title`}>
      <figcaption>
        <div>
          <Title id={`${id}-title`}>{props.title}</Title>
          <p className="figure-unit">{props.unit}</p>
        </div>
        {props.aside}
      </figcaption>
      {props.legend && props.legend.length > 0 && (
        <ul className="legend" aria-label="Légende">
          {props.legend.map(({ swatch, label }, index) => (
            <li key={index}>
              <i data-swatch={swatch} aria-hidden="true" />
              {label}
            </li>
          ))}
        </ul>
      )}
      <div className="figure-body">{props.children}</div>
      {props.warnings && props.warnings.length > 0 && <Notice>{props.warnings}</Notice>}
      <footer>
        <p>
          <span>{typeof props.scope === 'string' ? props.scope.replace(/\.?$/, '.') : props.scope}</span>{' '}
          <span>Source : {sourceLabel(props.source)}.</span>
        </p>
        <div>
          <button
            type="button"
            aria-expanded={open === 'method'}
            aria-controls={`${id}-panel`}
            onClick={() => toggle('method')}
          >
            <Info size={15} aria-hidden="true" />
            Méthode<span className="sr-only"> : {props.title}</span>
          </button>
          <button
            type="button"
            aria-expanded={open === 'table'}
            aria-controls={`${id}-panel`}
            onClick={() => toggle('table')}
          >
            <Table2 size={15} aria-hidden="true" />
            Tableau<span className="sr-only"> : {props.title}</span>
          </button>
        </div>
      </footer>
      <div id={`${id}-panel`} className="figure-panel" hidden={!open}>
        {open === 'method' && (
          <>
            <div className="note">{props.method}</div>
            {props.metrics && (
              <Suspense fallback={<p className="note">Lecture des définitions</p>}>
                <dl className="legend-list">
                  <Definitions ids={props.metrics} />
                </dl>
              </Suspense>
            )}
          </>
        )}
        {open === 'table' && (
          <DataTable
            caption={`${props.title} (${props.unit})`}
            columns={props.table.columns}
            rows={props.table.rows}
            rowKey={(_, i) => i}
            hideCaption
          />
        )}
      </div>
    </figure>
  )
}
