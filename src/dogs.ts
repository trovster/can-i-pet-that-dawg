import type { Likes } from './Mood'

export interface Breed extends Likes {
  id: string
  name: string
  /** Comfortable stroke speed, in metres a second on the dog. */
  pace: Likes['pace']
  /**
   * The tail: how far it swings (degrees), wags a second, how much of the back end joins in (degrees), how far the whole tail
   * lifts, and how much each of its six joints curls (degrees).
   */
  wag: { angle: number; beat: number; hips: number; lift: number; curl: number }
  /** Pitch of its woof: 1 is the husky. */
  voice: number
  colour: string
  /** Not built yet: left off the chooser. */
  soon?: true
}

export const dogs: Breed[] = [
  { id: 'husky', name: 'Husky', pace: [0.06, 0.5], spot: 'chest', wag: { angle: 26, beat: 1.9, hips: 6, lift: 70, curl: 24 }, voice: 1, colour: '#8fb3c9' },
  { id: 'cockapoo', name: 'Cockapoo', pace: [0.04, 0.9], spot: 'ears', wag: { angle: 34, beat: 3.2, hips: 10, lift: 45, curl: 6 }, voice: 1.5, colour: '#e8b98a' },
  { id: 'labrador', name: 'Labrador', pace: [0.25, 1], spot: 'belly', wag: { angle: 38, beat: 2.3, hips: 9, lift: 50, curl: 0 }, voice: 0.8, colour: '#8fb58c' },
  { id: 'dachshund', name: 'Dachshund', pace: [0.12, 0.55], spot: 'back', wag: { angle: 30, beat: 4.2, hips: 5, lift: 45, curl: 3 }, voice: 1.7, colour: '#d9938a', soon: true },
  { id: 'corgi', name: 'Corgi', pace: [0.08, 0.5], spot: 'rump', wag: { angle: 24, beat: 3.4, hips: 15, lift: 20, curl: 0 }, voice: 1.35, colour: '#9fa8d4', soon: true },
  { id: 'greyhound', name: 'Greyhound', pace: [0.04, 0.32], spot: 'chin', wag: { angle: 42, beat: 1.5, hips: 5, lift: 38, curl: 5 }, voice: 0.9, colour: '#b9a3c4', soon: true },
]
