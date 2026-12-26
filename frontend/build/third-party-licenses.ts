/**
 * Build plugin: writes third-party-licenses.json with name, version, licence and licence text of
 * every npm package that ends up in the production bundle (the bundle is distributed to the
 * visitor's browser, so MIT/BSD/Apache/OFL notices must be available). No extra dependencies.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'

export interface ThirdPartyLicense {
  name: string
  version: string
  license: string
  text: string
}

const LICENSE_FILE = /^(licen[sc]e|copying|notice)(\.|$)/i

function licenseText(dir: string): string {
  if (!existsSync(dir)) return ''
  const file = readdirSync(dir).find((f) => LICENSE_FILE.test(f))
  return file ? readFileSync(join(dir, file), 'utf8').trim() : ''
}

/** "…/node_modules/@scope/pkg/sub/file.js?x" -> ["…/node_modules/@scope/pkg", "@scope/pkg", "sub"] */
export function packageOf(id: string): [string, string, string] | null {
  const path = id.replace(/\\/g, '/').replace(/^\0/, '').split('?')[0]!
  const at = path.lastIndexOf('/node_modules/')
  if (at < 0) return null
  const parts = path.slice(at + '/node_modules/'.length).split('/')
  const nameParts = parts[0]!.startsWith('@') ? parts.slice(0, 2) : parts.slice(0, 1)
  const name = nameParts.join('/')
  return [path.slice(0, at) + '/node_modules/' + name, name, parts[nameParts.length] ?? '']
}

export function collectLicenses(moduleIds: Iterable<string>): ThirdPartyLicense[] {
  const found = new Map<string, ThirdPartyLicense>()
  for (const id of moduleIds) {
    const pkg = packageOf(id)
    if (!pkg) continue
    const [root, name, sub] = pkg
    const manifestPath = join(root, 'package.json')
    if (!existsSync(manifestPath)) continue
    const manifest = JSON.parse(readFileSync(manifestPath, 'utf8')) as {
      version?: string
      license?: string
    }
    // Fonts and icon sets in @quasar/extras carry their own licences in their sub-folder.
    const subLicense = sub && sub !== 'package.json' ? licenseText(join(root, sub)) : ''
    const entryName = subLicense ? `${name}/${sub}` : name
    const key = `${entryName}@${manifest.version}`
    if (found.has(key)) continue
    found.set(key, {
      name: entryName,
      version: manifest.version ?? '',
      license: subLicense ? (subLicense.match(/Apache License|SIL Open Font|MIT/)?.[0] ?? 'siehe Text') : (manifest.license ?? 'siehe Text'),
      text: subLicense || licenseText(root) || licenseText(dirname(root)),
    })
  }
  return [...found.values()].sort((a, b) => a.name.localeCompare(b.name))
}

/**
 * Only the parts of Vite's plugin interface used here. Quasar brings its own Vite version, whose
 * `Plugin` type does not match the one of the Vite version npm installs at the top level.
 */
interface LicensesPlugin {
  name: string
  apply: 'build'
  generateBundle(this: {
    emitFile(file: { type: 'asset'; fileName: string; source: string }): string
    getModuleIds(): Iterable<string>
  }): void
}

export function thirdPartyLicenses(): LicensesPlugin {
  return {
    name: 'medicalpractice-third-party-licenses',
    apply: 'build',
    generateBundle() {
      this.emitFile({
        type: 'asset',
        fileName: 'third-party-licenses.json',
        source: JSON.stringify(collectLicenses(this.getModuleIds()), null, 1),
      })
    },
  }
}
