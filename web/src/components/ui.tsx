import { ArrowRight, ChevronDown, Info, Search } from 'lucide-react'
import { Children, createContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router'

export const Logo = () => (
  <span className="brand">
    <svg viewBox="0 0 60 60" fill="none" stroke="currentColor" aria-hidden="true">
      <path d="M49 17a23 23 0 1 0 0 26M54 30H29" strokeWidth="2" />
    </svg>
    CORDE
  </span>
)

export const Eyeline = ({ items }: { items: ReactNode[] }) => (
  <div className="eyeline">
    {items.map((item, index) => (
      <span key={index} style={{ display: 'contents' }}>
        {index > 0 && <i aria-hidden="true" />}
        <span>{item}</span>
      </span>
    ))}
  </div>
)

/** Titre dans le style de la marque : le point final est bleu. */
export const Dotted = ({ children }: { children: string }) => (
  <>
    {children}
    <span className="dot" aria-hidden="true">
      .
    </span>
  </>
)

/** Texte du moteur dont les adresses deviennent des liens : citer une source, c'est aussi permettre d'y aller. */
export const Linked = ({ text }: { text: string }) => (
  <>
    {text.split(/(https:\/\/[^\s),]+)/).map((part, i) =>
      i % 2 ? (
        <a key={i} href={part} rel="noreferrer">
          {part}
        </a>
      ) : (
        part
      ),
    )}
  </>
)

interface HeadProps {
  eyeline: ReactNode[]
  title: string
  lead?: ReactNode
  children?: ReactNode
}
export const PageHead = ({ eyeline, title, lead, children }: HeadProps) => (
  <header className="head">
    <div>
      <Eyeline items={eyeline} />
      <h1>
        <Dotted>{title}</Dotted>
      </h1>
      {lead && <p>{lead}</p>}
    </div>
    {children && <div className="controls">{children}</div>}
  </header>
)

/** Niveau du prochain titre : 2 sous le titre de la page, 3 dans une section. La lecture par titres reste continue. */
export const HeadingLevel = createContext<2 | 3>(2)

interface SectionProps {
  title: string
  lead?: ReactNode
  aside?: ReactNode
  id?: string
  children: ReactNode
}
export const Section = ({ title, lead, aside, id, children }: SectionProps) => (
  <section className="section" id={id} aria-label={title}>
    <header>
      <div>
        <h2>
          <Dotted>{title}</Dotted>
        </h2>
        {lead && <p>{lead}</p>}
      </div>
      {aside}
    </header>
    <HeadingLevel value={3}>{children}</HeadingLevel>
  </section>
)

export const More = ({ to, children }: { to: string; children: ReactNode }) => (
  <Link className="link" to={to} viewTransition>
    {children}
    <ArrowRight size={16} aria-hidden="true" />
  </Link>
)

/** Choix affiché dès le clic. L'adresse, sa source, ne change qu'une fois les données de la nouvelle vue prêtes. */
function useShown<T>(value: T) {
  const [shown, setShown] = useState(value)
  const [last, setLast] = useState(value)
  if (last !== value) {
    setLast(value)
    setShown(value)
  }
  return [shown, setShown] as const
}

/** Le texte tapé reste celui du champ tant qu'il a le focus : le lire dans l'adresse ferait perdre des lettres. */
export function SearchField(props: { label: string; value: string; onChange: (value: string) => void }) {
  const [text, setText] = useState(props.value)
  const field = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (document.activeElement !== field.current) setText(props.value)
  }, [props.value])
  return (
    <label className="search">
      <Search size={17} aria-hidden="true" />
      <span className="sr-only">{props.label}</span>
      <input
        ref={field}
        type="search"
        placeholder={props.label}
        value={text}
        onChange={({ target }) => {
          setText(target.value)
          props.onChange(target.value)
        }}
      />
    </label>
  )
}

export interface Option {
  readonly value: string
  readonly label: string
}
interface SelectProps {
  label: string
  value: string
  options: readonly Option[]
  onChange: (value: string) => void
}
export function Select({ label, value, options, onChange }: SelectProps) {
  const [shown, setShown] = useShown(value)
  return (
    <label className="select">
      <span>{label}</span>
      <b aria-hidden="true">{options.find((option) => option.value === shown)?.label ?? 'Choisir'}</b>
      <ChevronDown size={16} aria-hidden="true" />
      <select
        value={shown}
        onChange={({ target }) => {
          setShown(target.value)
          onChange(target.value)
        }}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}

/** Choix unique affiché en ligne. Les boutons gardent l'ordre de tabulation, sans piège au clavier. */
export function Tabs<T extends string>(props: {
  label: string
  value: T
  options: readonly { value: T; label: string }[]
  onChange: (value: T) => void
}) {
  const [shown, setShown] = useShown(props.value)
  const choose = (value: T) => {
    setShown(value)
    props.onChange(value)
  }
  return (
    <div className="tabs" role="group" aria-label={props.label}>
      {props.options.map(({ value, label }) => (
        <button key={value} type="button" aria-pressed={value === shown} onClick={() => choose(value)}>
          {label}
        </button>
      ))}
    </div>
  )
}

export const Notice = ({ title, children }: { title?: string; children?: ReactNode }) => {
  const items = Children.toArray(children)
  if (!title && !items.length) return null
  return (
    <div className="notice" role="note">
      <Info size={17} aria-hidden="true" />
      <div>
        {title && <strong>{title} </strong>}
        {items.length > 1 ? (
          <ul>
            {items.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        ) : (
          items
        )}
      </div>
    </div>
  )
}

export const Empty = ({ title, children }: { title: string; children?: ReactNode }) => (
  <div className="empty">
    <strong>{title}</strong>
    {children}
  </div>
)

export const Stats = ({ items }: { items: { label: string; value: ReactNode; detail?: ReactNode }[] }) => (
  <dl className="stats">
    {items.map(({ label, value, detail }) => (
      <div key={label}>
        <dt>{label}</dt>
        <dd>
          {value}
          {detail && <small>{detail}</small>}
        </dd>
      </div>
    ))}
  </dl>
)
