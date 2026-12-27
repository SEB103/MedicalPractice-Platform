/**
 * Until December 2026 every address had a "#" (`/#/kontakt`). Links in e-mails that were sent before
 * must keep working, so the router sends them on to the plain address. Returns `undefined` for a
 * section of a page (`#main-content`).
 */
export function addressFromOldLink(hash: string): string | undefined {
  if (!hash.startsWith('#/')) return undefined
  // One leading slash only: "//host" would be another website.
  return '/' + hash.slice(1).replace(/^[/\\]+/, '')
}
