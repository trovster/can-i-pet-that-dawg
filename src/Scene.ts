import {
  DirectionalLight, MathUtils, Mesh, NeutralToneMapping, PCFShadowMap, PerspectiveCamera, PlaneGeometry, PMREMGenerator,
  Box3, Scene, ShadowMaterial, Vector3, WebGLRenderer,
} from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import type { Dog } from './Dog'

const FACE = 35 // degrees round from side-on, towards the dog's face
const TAIL = -14 // and towards its tail, to show off the wag

/**
 * Puts the camera just far enough back to fit the whole dog, with room for a raised tail. `angle` is in degrees round from
 * side-on, towards the face; `low` (0-1) leaves room underneath for the wag card.
 */
export function frame(camera: PerspectiveCamera, dog: Box3, angle = FACE, low = 0) {
  const box = dog.clone(), tall = dog.max.y - dog.min.y
  box.max.y += tall * 0.08
  box.min.y -= tall * 0.24 * low
  const size = box.getSize(new Vector3()), mid = box.getCenter(new Vector3())
  const a = MathUtils.degToRad(angle), tilt = MathUtils.degToRad(9)
  const back = new Vector3(Math.cos(a) * Math.cos(tilt), Math.sin(tilt), Math.sin(a) * Math.cos(tilt))
  const right = new Vector3(0, 1, 0).cross(back).normalize(), up = back.clone().cross(right)
  const half = Math.tan(MathUtils.degToRad(camera.fov / 2)), tv = half * 0.96, th = half * camera.aspect * 1.04
  let far = 0
  for (let i = 0; i < 8; i++) {
    const c = new Vector3(i & 1 ? 0.5 : -0.5, i & 2 ? 0.5 : -0.5, i & 4 ? 0.5 : -0.5).multiply(size)
    const z = c.dot(back)
    far = Math.max(far, z + Math.abs(c.dot(right)) / th, z + Math.abs(c.dot(up)) / tv)
  }
  camera.position.copy(mid).addScaledVector(back, far)
  camera.lookAt(mid)
}

/** The studio: one dog, soft light, a plain colour behind (CSS, so the canvas is see-through) and a shadow on the floor. */
export class Stage {
  readonly renderer: WebGLRenderer
  readonly scene = new Scene()
  readonly camera = new PerspectiveCamera(24, 1, 0.1, 40)
  private key = new DirectionalLight(0xfff1de, 2.4)
  private dog: Dog | null = null
  private angle = FACE
  private wagging = new Box3() // the dog with room for its raised tail
  /** Where to look from: the face, or the tail once it wags. */
  view: 'face' | 'tail' = 'face'

  readonly canvas: HTMLCanvasElement

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas
    this.renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' })
    this.renderer.toneMapping = NeutralToneMapping
    this.renderer.toneMappingExposure = 1.05
    this.renderer.shadowMap.enabled = true
    this.renderer.shadowMap.type = PCFShadowMap
    const pmrem = new PMREMGenerator(this.renderer)
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
    this.scene.environmentIntensity = 0.62
    pmrem.dispose()
    this.key.castShadow = true
    this.key.shadow.mapSize.set(1024, 1024)
    this.key.shadow.radius = 5
    this.key.shadow.normalBias = 0.012
    const rim = new DirectionalLight(0xcfe2ff, 1.1)
    rim.position.set(-3, 2.5, -3)
    const floor = new Mesh(new PlaneGeometry(12, 12), new ShadowMaterial({ opacity: 0.26 }))
    floor.rotation.x = -Math.PI / 2
    floor.receiveShadow = true
    this.scene.add(this.key, this.key.target, rim, floor)
  }

  show(dog: Dog) {
    this.clear()
    this.dog = dog
    this.angle = FACE
    this.view = 'face'
    this.wagging.copy(dog.box)
    this.scene.add(dog.root)
    const mid = dog.box.getCenter(new Vector3()), s = dog.size
    this.key.position.set(mid.x + s * 2.2, s * 3.4, mid.z + s * 1.9)
    this.key.target.position.copy(mid)
    const cam = this.key.shadow.camera, r = dog.box.getSize(new Vector3()).length() * 0.75
    Object.assign(cam, { left: -r, right: r, top: r, bottom: -r, near: 0.1, far: s * 9 })
    cam.updateProjectionMatrix()
    this.frame()
  }

  clear() {
    if (!this.dog) return
    this.scene.remove(this.dog.root)
    this.dog.dispose()
    this.dog = null
  }

  frame() {
    if (!this.dog) return
    const low = MathUtils.clamp((FACE - this.angle) / (FACE - TAIL), 0, 1), box = this.dog.box.clone()
    box.min.lerp(this.wagging.min, low)
    box.max.lerp(this.wagging.max, low)
    frame(this.camera, box, this.angle, low)
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas
    if (!w || !h) return
    this.renderer.setPixelRatio(Math.min(2, devicePixelRatio))
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.frame()
  }

  draw(dt: number) {
    const to = this.view === 'tail' ? TAIL : FACE
    if (this.view === 'tail') this.dog?.reach(this.wagging)
    if (this.view === 'tail' || Math.abs(this.angle - to) > 0.01) {
      this.angle = MathUtils.damp(this.angle, to, 0.9, dt)
      this.frame()
    }
    this.renderer.render(this.scene, this.camera)
  }
}
