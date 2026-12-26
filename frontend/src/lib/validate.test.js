import test from 'node:test'
import assert from 'node:assert/strict'
import { validateScenario } from './validate.js'

const ok = { batting_team: 'Mumbai Indians', bowling_team: 'Kings XI Punjab', overs: '12.3', runs: '113', wickets: '2', runs_last_5: '55', wickets_last_5: '0' }

test('valid scenario has no errors', () => assert.deepEqual(validateScenario(ok), {}))
test('overs range', () => { assert.ok(validateScenario({ ...ok, overs: '4' }).overs); assert.ok(validateScenario({ ...ok, overs: '21' }).overs) })
test('overs notation', () => assert.ok(validateScenario({ ...ok, overs: '12.8' }).overs))
test('wickets range', () => assert.ok(validateScenario({ ...ok, wickets: '11' }).wickets))
test('negative runs', () => assert.ok(validateScenario({ ...ok, runs: '-1' }).runs))
test('same teams', () => assert.ok(validateScenario({ ...ok, bowling_team: 'Mumbai Indians' }).bowling_team))
test('last5 cannot exceed totals', () => {
  assert.ok(validateScenario({ ...ok, runs_last_5: '200' }).runs_last_5)
  assert.ok(validateScenario({ ...ok, wickets: '1', wickets_last_5: '2' }).wickets_last_5)
})
test('empty fields', () => assert.ok(validateScenario({ ...ok, runs: '' }).runs))
