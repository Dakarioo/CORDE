const plain = (text: string) =>
  text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('fr').trim() // prettier-ignore

/** Recherche sans accents ni majuscules : chaque mot demandé doit figurer dans l'un des textes. */
export function matches(query: string, ...texts: string[]): boolean {
  const content = plain(texts.join(' '))
  return plain(query)
    .split(/\s+/)
    .every((word) => content.includes(word))
}
