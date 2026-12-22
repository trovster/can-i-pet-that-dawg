import './style.css'
import { Vector3 } from 'three'
import { Dog } from './Dog'
import { dogs, type Breed } from './dogs'
import { Hand } from './Hand'
import { calm, STAGES, step } from './Mood'
import { Stage } from './Scene'
import { readMuted, saveMuted, Sound } from './Sound'
import { UI } from './UI'

// iOS home-screen apps under the translucent status bar can lay out one status bar short of the screen, leaving a strip at the
// bottom, and report it inconsistently. A full-screen app is the size of the screen, so when the window is full width, size the
// game from the screen (--app-h) instead of the viewport, as page content: iOS doesn't paint position: fixed in that strip.
if ((navigator as Navigator & { standalone?: boolean }).standalone) {
  const root = document.documentElement
  root.classList.add('standalone')
  const fit = () => {
    const short = Math.min(screen.width, screen.height), long = Math.max(screen.width, screen.height), w = root.clientWidth
    root.style.setProperty('--app-h', w === short ? `${long}px` : w === long ? `${short}px` : '100%')
  }
  new ResizeObserver(fit).observe(root)
  addEventListener('load', fit)
}
// iPad Safari ignores user-scalable=no: stop a pinch zooming the page
for (const type of ['gesturestart', 'gesturechange']) document.addEventListener(type, (e) => e.preventDefault())

const app = document.querySelector<HTMLElement>('#app')!
app.innerHTML = '<canvas aria-label="A dog to stroke. Move your hand with the arrow keys." role="img"></canvas>'
const canvas = app.querySelector('canvas')!

// Dev shortcuts: ?dog=husky ?mood=90 ?zones (shows the zones) ?orbit (turns the camera freely)
const params = new URLSearchParams(location.search)

let stage: Stage
try {
  stage = new Stage(canvas)
} catch (e) {
  document.getElementById('splash')?.remove()
  app.innerHTML = '<p class="note">These dogs need WebGL, which this browser has turned off.</p>'
  throw e
}
const ui = new UI(app, dogs.filter((d) => !d.soon))
const hand = new Hand(canvas)
const still = matchMedia('(prefers-reduced-motion: reduce)')

let breed: Breed | null = null
let dog: Dog | null = null
let mood = calm()
let muted = readMuted()
let heartIn = 0
ui.setMuted(muted)

// Sound starts on the first tap or key: browsers only let audio start from a gesture, and for touch that is the end of a
// tap, not its start. Later gestures resume it if the system suspended it.
let sound: Sound | null = null
const wake = () => (sound ? sound.resume() : void (sound = new Sound(muted)))
for (const type of ['pointerup', 'keydown', 'click']) addEventListener(type, wake, { capture: true })
document.addEventListener('visibilitychange', () => (document.hidden ? sound?.pause() : sound?.resume()))

function begin(value = 0) {
  mood = calm(value)
  stage.view = 'face'
  hand.enabled = true
  ui.playing()
  if (breed) ui.stage(breed, mood.stage)
}

async function choose(b: Breed) {
  breed = b
  ui.loading(b)
  hand.at.set(canvas.clientWidth * 0.5, canvas.clientHeight * 0.45)
  if (sound) {
    sound.voice = b.voice
    sound.click()
  }
  try {
    const loaded = await Dog.load(b)
    if (breed !== b) return loaded.dispose() // gone back, or chosen another, while it loaded
    dog = loaded
  } catch (e) {
    console.error(e)
    if (breed === b) ui.failed(b)
    return
  }
  dog.onBeat = () => sound?.swish()
  dog.onThump = () => sound?.thump()
  stage.show(dog)
  if (params.has('zones')) for (const z of dog.zones) z.visible = true
  begin(Number(params.get('mood')) || 0)
  ui.ready()
}

function leave() {
  if (!breed) return
  breed = dog = null
  hand.enabled = false
  hand.lift()
  stage.clear()
  ui.home()
}

ui.onChoose = choose
ui.onBack = leave
ui.onAgain = () => {
  sound?.click()
  begin()
}
ui.onMute = () => {
  muted = !muted
  saveMuted(muted)
  sound?.setMuted(muted)
  ui.setMuted(muted)
}

const spot = new Vector3()
function frame(dt: number) {
  if (!dog || !breed) return
  const stroke = hand.update(dt, stage.camera, dog.zones, breed.pace)
  const before = mood
  mood = step(mood, breed, stroke, dt)

  if (stroke) dog.fur?.touch(hand.point, hand.move, mood.ruffling)
  dog.gentle = still.matches
  dog.update(dt, mood, stroke ? hand.point : null, stage.camera.position)

  if (mood.stage > before.stage) {
    ui.stage(breed, mood.stage)
    const name = STAGES[mood.stage]
    if (name === 'curious') sound?.sniff()
    else if (name === 'happy') sound?.sigh()
    else if (name === 'wag') {
      if (!still.matches) stage.view = 'tail'
      ui.wagged(breed, hand.via === 'keys')
      breed.id === 'husky' ? sound?.awoo() : sound?.woof()
    }
  }
  if (mood.why && !before.why) sound?.grumble()
  sound?.update(dt, stroke ? stroke.speed / breed.pace[1] : 0, mood.ruffling, mood.stage === 4)

  // hearts: from the hand on the spot, and from the dog's head once it wags
  if ((heartIn -= dt) < 0 && !still.matches && (mood.onSpot || mood.stage === 4)) {
    heartIn = mood.onSpot ? 0.28 : 0.9
    if (mood.onSpot) ui.heart(hand.at.x, hand.at.y)
    else {
      spot.set(0, dog.box.max.y * 0.95, dog.box.max.z * 0.7).project(stage.camera)
      ui.heart(((spot.x + 1) / 2) * canvas.clientWidth, ((1 - spot.y) / 2) * canvas.clientHeight)
    }
  }
  ui.moveHand(hand.at.x, hand.at.y, hand.via === 'keys' || (hand.via === 'mouse' && hand.over), hand.touching)
  stage.draw(dt)
}

let last = 0
stage.renderer.setAnimationLoop((now) => {
  const dt = Math.min(0.05, (now - last) / 1000)
  last = now
  frame(dt)
})
new ResizeObserver(() => stage.resize()).observe(canvas)
stage.resize()

const first = dogs.find((d) => d.id === params.get('dog'))
if (first) void choose(first)
else ui.home()

if (import.meta.env.DEV) {
  // lets test scripts inspect and steer the game
  Object.assign(window, { game: { stage, hand, ui, frame, get dog() { return dog }, get mood() { return mood }, set mood(m) { mood = m } } })
  if (params.has('orbit')) {
    const { OrbitControls } = await import('three/addons/controls/OrbitControls.js')
    new OrbitControls(stage.camera, canvas).target.set(0, 0.3, 0)
  }
}

const splash = document.getElementById('splash')
requestAnimationFrame(() => requestAnimationFrame(() => {
  splash?.classList.add('done')
  setTimeout(() => splash?.remove(), 450)
}))

// Offline: sw.js (emitted by the build) precaches the whole game. Needs https or localhost.
if (import.meta.env.PROD && 'serviceWorker' in navigator) navigator.serviceWorker.register(`${import.meta.env.BASE_URL}sw.js`)
