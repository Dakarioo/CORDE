import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router'
import { DataBoundary } from '../components/DataBoundary'
import { DataTable } from '../components/DataTable'
import { isWithheld } from '../components/NoDetail'
import { Empty, Linked, Notice, PageHead, Section, Stats, SearchField } from '../components/ui'
import { SUPPORTED } from '../data/contract'
import { useFile, useRelease } from '../data/hooks'
import { MODE, MODE_LABEL, MODE_NOTE } from '../data/mode'
import { date, number, plural } from '../utils/format'
import { matches } from '../utils/search'
import { Sources } from './parts/Sources'

const STEPS = [
  { title: 'Collecter', text: 'Python interroge les sources, garde chaque réponse brute et respecte leurs limites de débit.' },
  { title: 'Rapprocher', text: 'Deux sources décrivent la même course. Le moteur les aligne, puis signale leurs désaccords au lieu de les cacher.' },
  { title: 'Contrôler', text: 'Des contrôles de qualité précèdent chaque publication. Une course qui échoue n’est pas publiée.' },
  { title: 'Calculer', text: 'Rythme relatif, relais, duels, télémétrie : chaque indicateur a sa définition, ses exclusions et son intervalle quand il en faut un.' },
  { title: 'Publier', text: 'Le résultat est un ensemble de fichiers JSON décrits par des contrats versionnés. Le site n’exécute jamais Python.' },
  { title: 'Afficher', text: 'React lit ces fichiers à la demande, vérifie leur version et recalcule seulement les comparaisons choisies par le visiteur.' },
] // prettier-ignore

export default function Method() {
  return (
    <>
      <PageHead
        eyeline={['Méthode', 'Sources, calculs, limites']}
        title="Méthode"
        lead="D’où viennent les chiffres, comment ils sont calculés, et ce qu’ils ne disent pas."
      />
      <Section title="Données affichées" id="donnees" lead={MODE_NOTE[MODE]}>
        <div className="stack">
          <DataBoundary label="Lecture du manifeste">
            <Publication />
          </DataBoundary>
          {MODE === 'demo' && (
            <Notice title="Pourquoi une démonstration ?">
              Les fournisseurs des tours et de la télémétrie n’ont pas confirmé que CORDE peut remettre leurs données en
              ligne, et l’accès gratuit à une API ne vaut pas autorisation. Le site montre donc un championnat simulé,
              traité par le même moteur, avec les mêmes contrôles et les mêmes contrats que les courses réelles
              analysées en local.
            </Notice>
          )}
        </div>
      </Section>
      <DataBoundary label="Lecture des sources">
        <Sources />
      </DataBoundary>
      <Section title="De la source à l’écran" lead="Six étapes, chacune testée séparément.">
        <ol className="cards">
          {STEPS.map((step, i) => (
            <li key={step.title}>
              <div className="card">
                <span className="tagline">Étape {i + 1}</span>
                <strong>{step.title}</strong>
                <span>{step.text}</span>
              </div>
            </li>
          ))}
        </ol>
      </Section>
      <Section title="Ce que CORDE ne dit pas">
        <dl className="legend-list">
          <div>
            <dt>Le talent</dt>
            <dd>
              Un écart entre deux pilotes mêle la voiture, la stratégie, le trafic et les consignes. Entre coéquipiers,
              il reste plus lisible, jamais pur.
            </dd>
          </div>
          <div>
            <dt>L’usure des pneus</dt>
            <dd>
              Le temps au tour évolue aussi avec le carburant, la piste et la gestion. Aucune pente n’est présentée
              comme une dégradation.
            </dd>
          </div>
          <div>
            <dt>L’appui et la mécanique</dt>
            <dd>
              La voiture en trois dimensions sert de repère éditorial. Aucune mesure aérodynamique, de température ou
              d’effort n’existe dans les sources.
            </dd>
          </div>
          <div>
            <dt>L’écart exact entre deux tours</dt>
            <dd>Il est mesuré aux fins de secteur et estimé ailleurs, avec une incertitude tracée à chaque endroit.</dd>
          </div>
        </dl>
      </Section>
      <DataBoundary label="Lecture des définitions">
        <Dictionary />
      </DataBoundary>
    </>
  )
}

function Publication() {
  const { manifest } = useRelease()
  const bytes = manifest.files.reduce((sum, file) => sum + file.gzip_bytes, 0)
  return (
    <>
      <Stats
        items={[
          { label: 'Mode', value: MODE_LABEL[MODE] ?? 'Publication' },
          { label: 'Publication', value: date(manifest.published_at), detail: `Moteur ${manifest.engine_version}` },
          isWithheld('event')
            ? { label: 'Saisons', value: number(manifest.seasons?.length ?? 0), detail: 'Résultats officiels' }
            : {
                label: 'Grands Prix détaillés',
                value: number(manifest.partitions.length),
                detail: plural(manifest.seasons?.length ?? 0, 'saison'),
              },
          {
            label: 'Contrats',
            value: manifest.schema_version ?? 'n. d.',
            detail: `Version attendue par le site : ${SUPPORTED}`,
          },
          {
            label: 'Fichiers',
            value: number(manifest.files.length),
            detail: `${number(bytes / 1e6, 1)} Mo compressés, lus à la demande`,
          },
        ]}
      />
      <p className="note">
        {manifest.disclaimer} Attribution : <Linked text={manifest.attribution.join(' · ')} />. Licence :{' '}
        <a href={manifest.licence_url} rel="noreferrer">
          {manifest.licence}
        </a>
        .
      </p>
    </>
  )
}

function Dictionary() {
  const { metrics } = useFile('metrics', 'metrics.json')
  const [query, setQuery] = useState('')
  const { hash } = useLocation()
  const section = useRef<HTMLDivElement>(null)
  // La section n'existe qu'une fois ses données lues : le navigateur n'a pas pu y défiler lui-même.
  useEffect(() => {
    if (hash === '#indicateurs') section.current?.scrollIntoView()
  }, [hash])
  const found = metrics.filter((metric) => matches(query, metric.title, metric.definition, metric.unit))
  return (
    <div ref={section}>
      <Section
        title="Dictionnaire des indicateurs"
        id="indicateurs"
        lead={`${plural(metrics.length, 'indicateur')}, avec leur unité, leurs exclusions et leurs limites. Textes écrits et tenus à jour dans le moteur.`}
        aside={<SearchField label="Chercher un indicateur" value={query} onChange={setQuery} />}
      >
        {found.length ? (
          <DataTable
            caption="Dictionnaire des indicateurs"
            hideCaption
            rows={found}
            rowKey={(metric) => metric.id}
            columns={[
              { label: 'Indicateur', value: (metric) => metric.title },
              { label: 'Unité', value: (metric) => metric.unit },
              { label: 'Définition', value: (metric) => plain(metric.definition) },
              { label: 'Exclusions', value: (metric) => plain(metric.exclusions) || 'Aucune' },
              { label: 'Limites', value: (metric) => plain(metric.limits) || 'Aucune connue' },
            ]}
          />
        ) : (
          <Empty title="Aucun indicateur trouvé">
            Essayer un mot plus court, par exemple « rythme » ou « secteur ».
          </Empty>
        )}
      </Section>
    </div>
  )
}
const plain = (text: string) => text.replace(/`/g, '')
