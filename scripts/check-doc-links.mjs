#!/usr/bin/env node
// Checks relative links and images in the repository's Markdown files: the target file must exist,
// and a "#anchor" on a Markdown target must match one of its headings. External links
// (http, https, mailto) are not fetched. Node.js only, no dependencies.
// Usage: node scripts/check-doc-links.mjs   (exit code 1 when a link is broken)
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const SKIP_DIRS = new Set(['.git', 'node_modules', '.venv', 'dist', '.quasar', 'test-results', 'playwright-report', '.auth', 'media', 'staticfiles'])

function markdownFiles(dir) {
  const files = []
  for (const name of readdirSync(dir)) {
    if (SKIP_DIRS.has(name)) continue
    const path = join(dir, name)
    if (statSync(path).isDirectory()) files.push(...markdownFiles(path))
    else if (name.endsWith('.md')) files.push(path)
  }
  return files
}

/** GitHub's heading anchors: lower case, punctuation removed, spaces to hyphens. */
function slug(heading) {
  return heading
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s_-]/gu, '')
    .replace(/\s/g, '-')
}

function anchors(file) {
  const text = readFileSync(file, 'utf8').replace(/```[\s\S]*?```/g, '')
  return new Set([...text.matchAll(/^#{1,6}\s+(.+?)\s*#*\s*$/gm)].map((m) => slug(m[1])))
}

const LINK = /!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)/g
const broken = []
let checked = 0
for (const file of markdownFiles(root)) {
  const text = readFileSync(file, 'utf8').replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '')
  for (const match of text.matchAll(LINK)) {
    const target = match[1]
    if (/^(https?:|mailto:|tel:)/i.test(target)) continue
    checked += 1
    const [pathPart, anchor] = target.split('#')
    const resolved = pathPart ? resolve(dirname(file), decodeURIComponent(pathPart)) : file
    const where = `${relative(root, file)}: ${target}`
    if (!existsSync(resolved)) broken.push(`${where} (missing file)`)
    else if (anchor && resolved.endsWith('.md') && !anchors(resolved).has(anchor.toLowerCase()))
      broken.push(`${where} (missing heading)`)
  }
}

if (broken.length) {
  console.error(`Broken documentation links (${broken.length}):\n- ${broken.join('\n- ')}`)
  process.exit(1)
}
console.log(`Documentation links OK (${checked} relative links checked).`)
