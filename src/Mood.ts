/** The rules of the game: strokes in, mood out. Pure, with no three.js and no randomness, so tests replay a round exactly. */

export const ZONES = ['head', 'ears', 'chin', 'chest', 'back', 'rump', 'belly', 'paws', 'tail'] as const
export type Zone = (typeof ZONES)[number]

export const STAGES = ['unsure', 'curious', 'happy', 'nearly', 'wag'] as const

// Tune these by playing: a first go should take 30-45 seconds, and about 15 once you know the spot.
const NICE = 5 // mood a second in a nice place
const SPOT = 10 // mood a second on the spot
const STAGE_AT = [0, 25, 50, 75, 100]
const WITH_FUR = 0.3 // how closely a stroke must follow the fur (cosine of the angle)
const TOO_FAST = 2 // times the dog's top pace
const PATIENCE = 0.25 // seconds of being annoyed before the dog pulls away: a slip on to the tail is forgiven
const SULK = 1 // seconds when strokes don't count
const COST = 5
const REST = 1.5 // seconds without a stroke before the mood falls
const FALL = 2 // mood a second
const HINT = 10 // seconds of stroking elsewhere before the dog glances at its spot

const LIES_BACK = new Set<Zone>(['head', 'back', 'rump']) // fur that must be stroked towards the tail
const NO_GO = new Set<Zone>(['paws', 'tail'])

/** What the hand is doing: where, how fast (metres a second), and how much of that is towards the tail (-1 to 1). */
export interface Stroke {
  zone: Zone
  speed: number
  along: number
}

export interface Likes {
  pace: [number, number]
  spot: Zone
}

export interface Mood {
  value: number
  /** Index into STAGES. Never goes down. */
  stage: number
  /** This stroke is filling the mood. */
  good: boolean
  onSpot: boolean
  /** The spot has been found this round. */
  found: boolean
  /** Going against the fur. */
  ruffling: boolean
  /** Seconds left of sulking, and what caused it. */
  sulk: number
  why: 'fast' | 'paws' | 'tail' | null
  /** Seconds since the last stroke, of building annoyance, and of looking for the spot. */
  idle: number
  bother: number
  search: number
  hint: boolean
}

export const calm = (value = 0): Mood => ({
  value, stage: stageOf(value), good: false, onSpot: false, found: false, ruffling: false,
  sulk: 0, why: null, idle: 0, bother: 0, search: 0, hint: false,
})

const stageOf = (value: number) => STAGE_AT.findLastIndex((at) => value >= at)

/** How well a speed suits the dog: 1 inside its pace, fading to 0 at twice the top. */
const suits = (speed: number, [slow, quick]: Likes['pace']) =>
  speed < slow ? 0 : Math.min(1, Math.max(0, (quick * TOO_FAST - speed) / (quick * (TOO_FAST - 1))))

export function step(m: Mood, likes: Likes, stroke: Stroke | null, dt: number): Mood {
  const n: Mood = { ...m, good: false, onSpot: false, ruffling: false }
  const moving = stroke !== null && stroke.speed >= likes.pace[0]
  const won = m.stage === STAGES.length - 1

  n.sulk = Math.max(0, m.sulk - dt)
  if (n.sulk === 0) n.why = null
  n.idle = moving ? 0 : m.idle + dt

  // A wagging dog forgives everything.
  const why = won || !stroke ? null
    : NO_GO.has(stroke.zone) ? (stroke.zone as 'paws' | 'tail')
    : stroke.speed > likes.pace[1] * TOO_FAST ? 'fast' : null
  n.bother = why ? m.bother + dt : 0
  const floor = STAGE_AT[m.stage]
  if (why && n.bother >= PATIENCE && n.sulk === 0) {
    n.sulk = SULK
    n.why = why
    n.bother = 0
    n.value = Math.max(floor, m.value - COST)
    return n
  }
  if (n.sulk > 0) return n

  if (stroke && moving && !why && !NO_GO.has(stroke.zone)) {
    n.ruffling = LIES_BACK.has(stroke.zone) && stroke.along < -WITH_FUR
    const lies = !LIES_BACK.has(stroke.zone) || stroke.along > WITH_FUR
    const fit = lies ? suits(stroke.speed, likes.pace) : 0
    n.good = fit > 0
    n.onSpot = n.good && stroke.zone === likes.spot
    n.found = m.found || n.onSpot
    n.value = Math.min(100, m.value + (n.onSpot ? SPOT : NICE) * fit * dt)
  } else if (n.idle > REST) n.value = Math.max(floor, m.value - FALL * dt)

  if (moving && !n.found) n.search = m.search + dt
  n.hint = !n.found && !won && n.search > HINT
  n.stage = Math.max(m.stage, stageOf(n.value))
  return n
}
