import { Plane, Raycaster, Vector2, Vector3, type Camera, type Object3D } from 'three'
import type { Stroke, Zone } from './Mood'

const SMOOTH = 0.1 // seconds: evens out jumpy pointer samples
const KEYS: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }

/** A finger, mouse or the arrow keys, turned into strokes on the dog. */
export class Hand {
  /** Where the hand is, in pixels from the top left of the canvas. */
  readonly at = new Vector2()
  /** The point it is touching on the dog, and the direction it is moving there (metres a second). */
  readonly point = new Vector3()
  readonly move = new Vector3()
  zone: Zone | null = null
  /** How the hand is being moved: touch needs no drawn hand, because the finger is there. */
  via: 'touch' | 'mouse' | 'keys' = 'mouse'
  over = false
  enabled = false

  private down: number | null = null
  private keys = new Set<string>()
  private ray = new Raycaster()
  // The dog's upright mid-plane, nose to tail. Movement is measured here: hit points on the body would jump as the hand
  // crosses from a leg to the belly.
  private plane = new Plane(new Vector3(1, 0, 0), 0)
  private now = new Vector3()
  private last: Vector3 | null = null
  private speed = 0

  private canvas: HTMLCanvasElement

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas
    canvas.addEventListener('pointerdown', (e) => {
      if (!this.enabled || this.down !== null || e.button) return
      canvas.setPointerCapture(e.pointerId)
      this.down = e.pointerId
      this.last = null
      this.track(e)
    })
    canvas.addEventListener('pointermove', (e) => {
      if (this.down === null || e.pointerId === this.down) this.track(e)
    })
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const)
      canvas.addEventListener(type, (e) => e.pointerId === this.down && this.lift())
    canvas.addEventListener('pointerleave', () => (this.over = false))
    addEventListener('keydown', (e) => {
      if (!this.enabled || !KEYS[e.key]) return
      e.preventDefault()
      this.via = 'keys'
      this.keys.add(e.key)
    })
    addEventListener('keyup', (e) => this.keys.delete(e.key))
    addEventListener('blur', () => this.lift())
    document.addEventListener('visibilitychange', () => this.lift())
  }

  get touching() {
    return this.down !== null || this.keys.size > 0
  }

  lift() {
    this.down = null
    this.keys.clear()
    this.last = null
  }

  private track(e: PointerEvent) {
    const box = this.canvas.getBoundingClientRect()
    this.via = e.pointerType === 'mouse' ? 'mouse' : 'touch'
    this.over = true
    this.at.set(e.clientX - box.left, e.clientY - box.top)
  }

  /** Once a frame. `pace` is the dog's: the arrow keys always move at a speed it likes. */
  update(dt: number, camera: Camera, zones: Object3D[], pace: [number, number]): Stroke | null {
    const { clientWidth: w, clientHeight: h } = this.canvas
    const cast = () => this.ray.setFromCamera(new Vector2((this.at.x / w) * 2 - 1, 1 - (this.at.y / h) * 2), camera)
    if (this.keys.size) {
      // pixels per metre, from two rays 10 px apart on the mid-plane
      cast()
      const a = this.ray.ray.intersectPlane(this.plane, new Vector3())
      this.at.y += 10
      cast()
      const b = this.ray.ray.intersectPlane(this.plane, new Vector3())
      this.at.y -= 10
      const px = a && b ? 10 / Math.max(1e-4, a.distanceTo(b)) : 300
      const dir = new Vector2()
      for (const k of this.keys) dir.add(new Vector2(...KEYS[k]))
      this.at.addScaledVector(dir.normalize(), ((pace[0] + pace[1]) / 2) * px * dt)
      this.at.clamp(new Vector2(0, 0), new Vector2(w, h))
    }

    this.zone = null
    if (!this.touching || !this.enabled) {
      this.last = null
      this.speed = 0
      this.move.set(0, 0, 0)
      return null
    }
    cast()
    const hit = this.ray.intersectObjects(zones, false)[0]
    if (!this.ray.ray.intersectPlane(this.plane, this.now)) return null
    const k = 1 - Math.exp(-dt / SMOOTH)
    if (this.last && dt > 0) {
      const v = this.now.clone().sub(this.last).divideScalar(dt)
      this.speed += (v.length() - this.speed) * k
      this.move.lerp(v, k)
    } else {
      this.speed = 0
      this.move.set(0, 0, 0)
    }
    this.last = (this.last ?? new Vector3()).copy(this.now)
    if (!hit) return null
    this.point.copy(hit.point)
    this.zone = hit.object.name.replace('zone_', '') as Zone
    // the dog faces +Z, so towards the tail is -Z; the head's fur also lies down the back of the neck
    return { zone: this.zone, speed: this.speed, along: -this.move.z / Math.max(1e-4, this.move.length()) }
  }
}
