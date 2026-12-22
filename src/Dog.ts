import { Box3, MathUtils, Mesh, MeshStandardMaterial, Object3D, Quaternion, SkinnedMesh, Texture, Vector3, type Bone } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import type { Breed } from './dogs'
import { Fur } from './Fur'
import type { Mood } from './Mood'

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
const { damp, clamp, degToRad, radToDeg } = MathUtils
const X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0), Z = new Vector3(0, 0, 1)
const TAIL = [1, 2, 3, 4, 5, 6]

interface Joint {
  bone: Object3D
  rest: Quaternion
  /** Rest orientation in the model's own axes, and its inverse. */
  frame: Quaternion
  unframe: Quaternion
  home: Vector3
  /** Which way the bone points at rest. */
  way: Vector3
}

/** Everything the pose is made of, in degrees unless it says otherwise. Each value eases towards its target. */
const pose = () => ({
  ears: 0, // back (-) to forward (+)
  nod: 0, turn: 0, tilt: 0, // head: down, towards the dog's left, ear to shoulder
  look: 0, peek: 0, // eyes: sideways, down
  neck: 0,
  lean: 0, // 0-1, towards the hand
  crouch: 0, // 0-1
  jaw: 0, tongue: 0, // tongue 0-1
  soft: 0, worry: 0, // face shapes, 0-1
  lift: 0, // tail: 0-1 of the breed's raised tail
  tuck: 0, // tail: 0-1
  sway: 0, // tail and hips: 0-1 of the breed's full wag
  thump: 0, // back leg: 0-1
})

export class Dog {
  readonly zones: Mesh[] = []
  readonly fur: Fur | null
  readonly box = new Box3()
  readonly size: number
  /** Called on every wag, at the end of each swing. */
  onBeat?: () => void
  onThump?: () => void
  /** Slower, smaller movement for people who ask for less. */
  gentle = false

  private joints = new Map<string, Joint>()
  private skins: Mesh[] = []
  private now = pose()
  private time = 0
  private phase = 0
  private blinkIn = 2
  private blink = 0
  private flickIn = 3
  private flick = 0
  private twitchIn = 1
  private twitch = 0
  private sniff = 0
  private thumped = false

  static async load(breed: Breed) {
    const { scene } = await loader.loadAsync(`${import.meta.env.BASE_URL}assets/models/${breed.id}.glb`)
    return new Dog(breed, scene)
  }

  readonly breed: Breed
  readonly root: Object3D

  constructor(breed: Breed, root: Object3D) {
    this.breed = breed
    this.root = root
    root.updateMatrixWorld(true)
    let coat: MeshStandardMaterial | null = null
    root.traverse((o) => {
      if (o.name.startsWith('zone_')) {
        // a zone with several primitives loads as a group of meshes
        o.traverse((m) => {
          if (!(m instanceof Mesh)) return
          m.name = o.name
          m.visible = false // rays still hit it
          this.zones.push(m)
        })
      } else if (o instanceof Mesh && !o.name.startsWith('zone_')) {
        o.castShadow = o.receiveShadow = true
        if (o instanceof SkinnedMesh) o.frustumCulled = false // posed bones move it outside its rest bounds
        if (o.morphTargetDictionary) this.skins.push(o)
        if (o.material instanceof MeshStandardMaterial && o.material.name === 'coat') coat = o.material
        this.box.expandByObject(o)
      }
      if ((o as Bone).isBone) this.addJoint(o)
    })
    for (const j of this.joints.values()) {
      const child = j.bone.children.find((c) => (c as Bone).isBone && c.name.replace(/\d/, '') === j.bone.name.replace(/\d/, ''))
      const at = j.bone.getWorldPosition(new Vector3())
      if (child) j.way.copy(child.getWorldPosition(new Vector3())).sub(at).normalize()
      else if (j.bone.parent && this.joints.has(j.bone.parent.name)) j.way.copy(at).sub(j.bone.parent.getWorldPosition(new Vector3())).normalize()
    }
    this.size = this.box.max.y - this.box.min.y
    this.fur = coat && new Fur(coat, this.size)
  }

  private addJoint(bone: Object3D) {
    const frame = bone.getWorldQuaternion(new Quaternion())
    this.joints.set(bone.name, {
      bone, frame, rest: bone.quaternion.clone(), unframe: frame.clone().invert(), home: bone.position.clone(), way: new Vector3(0, 0, -1),
    })
  }

  /** Turns a bone from its rest pose about the model's own axes, whatever its roll: +X nose down, +Y to the dog's left, +Z ear to shoulder. */
  private turn(name: string, q: Quaternion) {
    const j = this.joints.get(name)
    j?.bone.quaternion.copy(j.rest).multiply(j.unframe).multiply(q).multiply(j.frame)
  }

  private bend(name: string, x: number, y = 0, z = 0) {
    this.turn(name, new Quaternion().setFromAxisAngle(Y, degToRad(y)).multiply(q1.setFromAxisAngle(X, degToRad(x))).multiply(q2.setFromAxisAngle(Z, degToRad(z))))
  }

  /** Moves a bone from its rest position, in metres along the model's axes. */
  private shift(name: string, x: number, y: number, z: number) {
    const j = this.joints.get(name)
    if (!j?.bone.parent) return
    const p = this.joints.get(j.bone.parent.name)
    j.bone.position.set(x, y, z)
    if (p) j.bone.position.applyQuaternion(p.unframe)
    j.bone.position.add(j.home)
  }

  /** `hand` is the point being stroked, or null. `eye` is the camera. */
  update(dt: number, mood: Mood, hand: Vector3 | null, eye: Vector3) {
    const t = (this.time += dt)
    const { wag } = this.breed
    const to = pose()
    const stage = mood.stage
    const head = this.joints.get('head')!.bone.getWorldPosition(v1)

    // the mood sets the pose
    if (stage === 0) Object.assign(to, { ears: -20, nod: 7, turn: -4, look: 4, worry: 0.45, neck: 5 })
    else if (stage === 1) Object.assign(to, { ears: 9, nod: -5, turn: 16, neck: -4, soft: 0.05 })
    else if (stage === 2) Object.assign(to, { ears: -6, nod: 0, turn: 18, soft: 0.8, lean: 0.4, lift: 0.12 })
    else if (stage === 3) Object.assign(to, { ears: 3, nod: -4, turn: 20, soft: 0.5, lean: 0.5, lift: 0.6, jaw: 5 })
    else Object.assign(to, { ears: -9, nod: -7, turn: 24, soft: 0.6, lean: 0.35, lift: 1, sway: 1, jaw: 19, tongue: 1 })

    // the head and eyes follow the hand, or the player
    const target = mood.hint && !hand ? null : hand
    const from = this.toward(head, target ?? eye)
    if (target) {
      const near = head.distanceTo(target) < this.size * 0.45 // being stroked on the head: push into it, don't stare at it
      to.turn += near ? 0 : clamp(from.y, -45, 45) * 0.4
      to.nod += near ? -3 : clamp(from.x, -25, 40) * 0.25
      to.look += clamp(from.y - to.turn, -15, 15) * (stage === 0 ? 0.9 : 0.6)
      to.peek += clamp(from.x - to.nod, -14, 14) * 0.5
    } else {
      if (stage === 4) to.turn = clamp(from.y, -58, 58) * 0.75 // beaming at the player
      to.look += clamp(from.y - to.turn, -13, 13)
    }
    if (mood.hint && Math.sin(t * 1.1) > 0.35) {
      const spot = this.zones.find((z) => z.name === `zone_${this.breed.spot}`)
      if (spot) {
        const way = this.toward(head, new Box3().setFromObject(spot).getCenter(v2))
        Object.assign(to, { turn: clamp(way.y, -55, 55), nod: clamp(way.x, -20, 35), look: clamp(way.y, -20, 20), peek: clamp(way.x, -12, 14) })
      }
    }

    if (mood.good) to.lean += 0.35
    if (mood.onSpot) {
      to.tilt += 13
      to.nod -= 6
      to.soft = 1
      to.worry = 0
      to.lean += 0.25
      to.thump = 1
    }
    if (mood.sulk > 0) {
      Object.assign(to, { ears: -30, turn: -16, nod: 10, tilt: 0, soft: 0, worry: 1, lean: -0.7, jaw: 0, tongue: 0, crouch: 0.6, lift: 0 })
      to.look = 15 // a look
      if (mood.why === 'tail') to.tuck = 1
    }

    // ease towards it
    const p = this.now
    for (const k of Object.keys(p) as (keyof typeof p)[]) p[k] = damp(p[k], to[k], k === 'sway' || k === 'lift' ? 2.6 : k === 'look' || k === 'peek' ? 11 : 5.5, dt)

    // the small things that keep it alive
    if ((this.blinkIn -= dt) < 0) [this.blinkIn, this.blink] = [1.8 + Math.random() * 4, 1]
    this.blink = Math.max(0, this.blink - dt / 0.17)
    if ((this.flickIn -= dt) < 0) [this.flickIn, this.flick] = [2 + Math.random() * 5, 1]
    this.flick = Math.max(0, this.flick - dt / 0.28)
    if (stage === 3 && !mood.sulk && (this.twitchIn -= dt) < 0) [this.twitchIn, this.twitch] = [0.7 + Math.random() * 1.2, 1]
    this.twitch = Math.max(0, this.twitch - dt / 0.4)
    this.sniff = damp(this.sniff, stage === 1 && Math.sin(t * 0.9) > 0.2 ? 1 : 0, 6, dt)
    const calmly = this.gentle ? 0.45 : 1
    const panting = p.jaw > 10 ? Math.sin(t * 15 * calmly) : 0
    const breath = Math.sin(t * (stage === 4 ? 5 : 1.9))
    const s = this.size

    // body: the legs hang from the root, so the feet stay planted while this moves
    const before = Math.sin(this.phase)
    this.phase += dt * wag.beat * calmly * Math.PI * 2 * (0.5 + 0.5 * p.sway)
    const swing = Math.sin(this.phase)
    if (p.sway > 0.4 && Math.cos(this.phase) * Math.cos(this.phase - 0.12) < 0 && before !== swing) this.beat(dt)
    const hips = wag.hips * p.sway * calmly
    const lean = clamp(p.lean, -1, 1)
    this.shift('pelvis', lean * 0.035 * s + swing * hips * 0.0016 * s, (breath * 0.003 - p.crouch * 0.035) * s, -p.crouch * 0.02 * s)
    this.bend('pelvis', p.crouch * -3, -swing * hips, -lean * 3.5 + swing * hips * 0.35)
    this.bend('spine', p.crouch * 3 + breath * 0.3, swing * hips * 0.95, lean * 1.5 - swing * hips * 0.3)
    this.bend('chest', breath * 0.5, -swing * hips * 0.25, 0)

    // head
    const sniffing = this.sniff * Math.sin(t * 21) * 1.3
    this.bend('neck', p.neck + p.nod * 0.4 - breath * 0.5, p.turn * 0.45, p.tilt * 0.3)
    this.bend('head', p.nod * 0.6 + sniffing + panting * 0.5, p.turn * 0.55, p.tilt * 0.8 + swing * p.sway * 1.6 * calmly)
    this.bend('jaw', p.jaw + panting * 2.2 * p.tongue)
    this.bend('tongue', p.tongue * (9 + panting * 5))
    this.shift('tongue', 0, 0, p.tongue * 0.028 * s)
    for (const e of ['eye_l', 'eye_r']) this.bend(e, p.peek, p.look)
    for (const [side, sign] of [['l', 1], ['r', -1]] as const) {
      const up = (this.joints.get(`ear_${side}_1`)?.way.y ?? 1) > 0 ? 1 : -1 // hanging ears swing the other way
      const flick = side === 'l' ? this.flick * Math.sin(this.flick * 9) * 13 : 0
      this.bend(`ear_${side}_1`, (p.ears * (up > 0 ? 1 : 0.6) + flick) * up, 0, (p.ears < 0 ? p.ears * (up > 0 ? 0.9 : 0.35) : 0) * sign * up)
      this.bend(`ear_${side}_2`, (p.ears * 0.4 + flick * 0.6) * up + panting * p.sway)
    }

    // tail: a wave runs down it, each joint a little behind the last
    TAIL.forEach((n, i) => {
      const j = this.joints.get(`tail_${n}`)
      if (!j) return
      const base = i === 0 ? wag.lift : wag.curl
      const rise = base * p.lift - p.tuck * (i === 0 ? 38 : 9)
      const flick = this.twitch * Math.sin(this.twitch * 10) * (i > 2 ? 14 : 3)
      const wave = Math.sin(this.phase - i * 0.42) * p.sway * calmly * wag.angle * (i === 0 ? 1 : 0.3) + flick
      const raise = q1.setFromAxisAngle(X, degToRad(rise))
      // swing sideways about the axis square to both the tail and the dog's width
      const axis = v2.copy(X).cross(v3.copy(j.way).applyQuaternion(raise)).normalize()
      this.turn(j.bone.name, new Quaternion().setFromAxisAngle(axis, degToRad(wave)).multiply(raise))
    })

    // the back leg thumps on the spot
    const beat = Math.max(0, Math.sin(t * 34 * calmly)) * p.thump
    if (beat < 0.2 && this.thumped) this.onThump?.()
    this.thumped = beat > 0.6 || (this.thumped && beat >= 0.2)
    this.bend('hind_l_1', -p.thump * 7 - beat * 9)
    this.bend('hind_l_2', p.thump * 13 + beat * 15)
    this.bend('hind_l_3', -p.thump * 8 - beat * 10)

    // face
    const lids = this.blink > 0 ? Math.sin(this.blink * Math.PI) : 0
    for (const m of this.skins) {
      const d = m.morphTargetDictionary!, w = m.morphTargetInfluences!
      if ('blink' in d) w[d.blink] = clamp(lids * (1 - p.soft * 0.5), 0, 1)
      if ('soft' in d) w[d.soft] = clamp(p.soft, 0, 1)
      if ('worry' in d) w[d.worry] = clamp(p.worry, 0, 1)
    }
    this.fur?.update(dt)
  }

  private beatIn = 0
  private beat(dt: number) {
    if (this.time - this.beatIn < dt * 3) return
    this.beatIn = this.time
    this.onBeat?.()
  }

  /** How far down (x) and to its left (y) the dog would turn its head to face a point, in degrees. */
  private toward(head: Vector3, at: Vector3) {
    const d = v3.copy(at).sub(head)
    return { x: radToDeg(Math.atan2(-d.y, Math.hypot(d.x, d.z))), y: radToDeg(Math.atan2(d.x, d.z)) }
  }

  /** Grows `box` to hold the tail where it is now. */
  reach(box: Box3) {
    const at = (i: number, v: Vector3) => this.joints.get(`tail_${i}`)!.bone.getWorldPosition(v)
    for (let i = 1; i < 6; i++) box.expandByPoint(at(i, v1))
    box.expandByPoint(at(6, v2).add(v2.clone().sub(v1).multiplyScalar(1.3))) // the tip is beyond the last joint
  }

  dispose() {
    this.root.traverse((o) => {
      if (!(o instanceof Mesh)) return
      o.geometry.dispose()
      for (const m of [o.material].flat()) {
        for (const v of Object.values(m)) if (v instanceof Texture) v.dispose()
        m.dispose()
      }
      if (o instanceof SkinnedMesh) o.skeleton.dispose()
    })
  }
}

const q1 = new Quaternion(), q2 = new Quaternion()
const v1 = new Vector3(), v2 = new Vector3(), v3 = new Vector3()
