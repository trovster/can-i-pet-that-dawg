import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { modules } from './harness.mjs'

const { server, result: [{ calm, step, ZONES }, { dogs }] } = await modules(['Mood', 'dogs'])
after(() => server.close())

const likes = { pace: [0.1, 0.5], spot: 'chest' }
const DT = 1 / 60
const run = (mood, stroke, seconds, l = likes) => {
  for (let t = 0; t < seconds; t += DT) mood = step(mood, l, stroke, DT)
  return mood
}
const on = (zone, speed = 0.3, along = 1) => ({ zone, speed, along })
const near = (a, b, by = 0.3) => assert(Math.abs(a - b) < by, `${a} is not near ${b}`)

test('a good stroke fills the mood, and the spot fills it twice as fast', () => {
  near(run(calm(), on('belly'), 2).value, 10)
  const spot = run(calm(), on('chest'), 2)
  near(spot.value, 20)
  assert(spot.onSpot && spot.found)
})

test('holding still, or crawling, adds nothing', () => {
  assert.equal(run(calm(), on('chest', 0), 1).value, 0)
  assert.equal(run(calm(), on('chest', 0.05), 1).value, 0)
})

test('the back only counts with the fur; a scratch counts in any direction', () => {
  assert(run(calm(), on('back', 0.3, 1), 1).value > 4)
  const against = run(calm(), on('back', 0.3, -1), 1)
  assert.equal(against.value, 0)
  assert(against.ruffling)
  assert(run(calm(), on('ears', 0.3, -1), 1).value > 4)
})

test('far too fast, the paws and the tail all make the dog pull away for a second', () => {
  for (const [stroke, why] of [[on('chest', 2), 'fast'], [on('paws'), 'paws'], [on('tail'), 'tail']]) {
    let m = run(calm(20), stroke, 0.3)
    assert.equal(m.why, why)
    near(m.value, 15)
    m = run(m, on('chest'), 0.5)
    near(m.value, 15)
    assert(run(m, on('chest'), 1).value > 18)
  }
  assert.equal(run(calm(20), on('tail'), 0.1).why, null, 'a slip is forgiven')
})

test('the mood falls after a rest, but never below the stage reached', () => {
  near(run(calm(20), null, 1.4).value, 20)
  near(run(calm(20), null, 3.5).value, 16)
  near(run(calm(30), null, 30).value, 25)
  near(run(calm(26), on('tail'), 0.3).value, 25)
})

test('the dog hints at its spot after ten seconds, until it is found', () => {
  assert(!run(calm(), on('belly'), 9).hint)
  const m = run(calm(), on('belly'), 11)
  assert(m.hint)
  assert(!run(m, on('chest'), 0.1).hint)
})

test('a wagging dog keeps wagging and forgives everything', () => {
  const m = run(run(calm(99), on('chest'), 1), on('tail', 5), 10)
  assert.equal(m.stage, 4)
  assert.equal(m.value, 100)
  assert.equal(m.why, null)
})

test('every dog can be won on its spot within 20 seconds, and no two share a spot', () => {
  for (const d of dogs) {
    assert(ZONES.includes(d.spot), d.id)
    const m = run(calm(), on(d.spot, (d.pace[0] + d.pace[1]) / 2), 20, d)
    assert.equal(m.stage, 4, d.id)
  }
  assert.equal(new Set(dogs.map((d) => d.spot)).size, dogs.length)
})
