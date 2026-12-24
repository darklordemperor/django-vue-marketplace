// Automated Clean Architecture boundary checker for Vue 3 Feature-First modules.
// Enforces:
// 1. features/<name>/domain/ must NEVER import vue, pinia, vue-router, core/http,
//    data/, or presentation/.
// 2. features/<name>/presentation/ must NEVER import data/ (no DTOs, DataSources,
//    or RepositoryImpls leaking into UI or Pinia stores).

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT_DIR = fileURLToPath(new URL('..', import.meta.url))
const FEATURES_DIR = join(ROOT_DIR, 'src', 'features')

function walkFiles(dir) {
  const results = []
  try {
    for (const entry of readdirSync(dir)) {
      const fullPath = join(dir, entry)
      const st = statSync(fullPath)
      if (st.isDirectory()) {
        results.push(...walkFiles(fullPath))
      } else if (/\.(ts|vue)$/.test(entry) && !entry.endsWith('.spec.ts')) {
        results.push(fullPath)
      }
    }
  } catch {
    // Directory may not exist yet
  }
  return results
}

function extractImports(content) {
  const imports = []
  const regex = /\bfrom\s+['"]([^'"]+)['"]|\bimport\(\s*['"]([^'"]+)['"]\s*\)/g
  let match
  while ((match = regex.exec(content)) !== null) {
    imports.push(match[1] ?? match[2])
  }
  return imports
}

const violations = []

for (const file of walkFiles(FEATURES_DIR)) {
  const relPath = relative(ROOT_DIR, file).split(sep).join('/')
  const parts = relPath.split('/')
  // src/features/<feature>/<layer>/...
  const layer = parts[3]
  const content = readFileSync(file, 'utf8')
  const imports = extractImports(content)

  if (layer === 'domain') {
    for (const imp of imports) {
      const forbiddenFramework =
        imp === 'vue' ||
        imp.startsWith('vue/') ||
        imp === 'pinia' ||
        imp === 'vue-router' ||
        imp.includes('/core/http') ||
        imp.includes('/data/') ||
        imp.includes('/presentation/') ||
        imp.startsWith('../data') ||
        imp.startsWith('../presentation')

      if (forbiddenFramework) {
        violations.push(`${relPath} [domain] -> forbidden import "${imp}"`)
      }
    }
  }

  if (layer === 'presentation') {
    for (const imp of imports) {
      const touchesDataLayer =
        imp.includes('/data/') ||
        imp.startsWith('../data') ||
        imp.startsWith('../../data') ||
        imp.endsWith('.dto') ||
        imp.endsWith('.datasource')

      if (touchesDataLayer) {
        violations.push(`${relPath} [presentation] -> forbidden data-layer leak "${imp}"`)
      }
    }
  }
}

if (violations.length > 0) {
  console.error('Clean Architecture boundary violations detected:')
  for (const v of violations) {
    console.error(`  - ${v}`)
  }
  process.exit(1)
}

console.log('Clean Architecture check passed: 0 boundary violations.')
