// The extension must use the same verdict words as the web app (roadmap, Phase C). This test
// proves that a plain JavaScript file can read them from web/ without a build step (D98), and
// that no display verdict of the API contract is left without a word.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import { VERDICTS } from '../../web/src/components/verdicts.ts'

const openapi = JSON.parse(readFileSync(new URL('../../backend/openapi.json', import.meta.url), 'utf8'))
const displayVerdicts = openapi.components.schemas.DisplayVerdict.enum

test('every display verdict of the contract has a word in the web app', () => {
  assert.ok(displayVerdicts.length > 0)
  assert.deepEqual(Object.keys(VERDICTS).sort(), [...displayVerdicts].sort())
  for (const verdict of displayVerdicts) assert.ok(VERDICTS[verdict].label, verdict)
})
