// @vitest-environment node
import { mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { createClient } from '@hey-api/openapi-ts'
import { afterAll, describe, expect, it } from 'vitest'

import config from '../../openapi-ts.config'

const root = fileURLToPath(new URL('../..', import.meta.url))

function filesOf(folder: string): Map<string, string> {
  const files = new Map<string, string>()
  for (const entry of readdirSync(folder, { recursive: true, withFileTypes: true })) {
    if (!entry.isFile()) continue
    const path = join(entry.parentPath, entry.name)
    const name = path
      .slice(folder.length + 1)
      .split('\\')
      .join('/')
    files.set(name, readFileSync(path, 'utf8').split('\r\n').join('\n'))
  }
  return files
}

describe('generated functions and types', () => {
  const output = mkdtempSync(join(tmpdir(), 'nagiflow-api-'))
  afterAll(() => rmSync(output, { recursive: true, force: true }))

  it('equal what the description generates', async () => {
    await createClient({
      ...(await config),
      input: join(root, 'openapi.json'),
      output,
      logs: { level: 'silent' },
    })
    const generated = filesOf(output)
    const committed = filesOf(join(root, 'src', 'api'))
    expect(Object.fromEntries(committed)).toEqual(Object.fromEntries(generated))
  })
})
