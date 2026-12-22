import type { Breed } from './dogs'

const icon = (d: string) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`
const BACK = icon('M15 5l-7 7 7 7')
const LOUD = icon('M4 9.5v5h3.5L12 18.5v-13L7.500 9.500zM15.500 9a4.200 4.200 0 0 1 0 6M18 6.500a7.800 7.800 0 0 1 0 11')
const QUIET = icon('M4 9.5v5h3.5L12 18.5v-13L7.500 9.500zM16 9.500l5 5M21 9.500l-5 5')
const HAND = `<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M20 33V15.500a4 4 0 0 1 8 0V11a4 4 0 0 1 8 0v3.500a4 4 0 0 1 8 0V20a4 4 0 0 1 8 0v18c0 11-7 19-18 19-8 0-12.500-3.500-16.500-10L11 36.500c-1.500-2.500-.7-5 1.300-6.200 2-1.100 4.300-.5 5.700 1.400z"/><path d="M28 15.500V30M36 14.500V30M44 20v11"/></svg>`

const say: Record<number, (name: string) => string> = {
  0: (n) => `The ${n} is unsure of you.`,
  1: (n) => `The ${n} looks curious.`,
  2: (n) => `The ${n} is happy, and leans into your hand.`,
  3: (n) => `The ${n}'s tail twitches. Nearly!`,
  4: (n) => `The ${n} is wagging its tail!`,
}

/** The chooser, the buttons, the wag card, and what floats over the dog. */
export class UI {
  onChoose?: (breed: Breed) => void
  onBack?: () => void
  onAgain?: () => void
  onMute?: () => void

  private root: HTMLElement
  private card: HTMLElement
  private hand: HTMLElement
  private standIn: HTMLImageElement
  private live: HTMLElement
  private note: HTMLElement
  private mute: HTMLButtonElement[]
  private chosen: HTMLButtonElement | null = null

  constructor(app: HTMLElement, dogs: Breed[]) {
    app.insertAdjacentHTML('beforeend', `
      <img class="stand-in" alt="" hidden>
      <div class="hand" hidden>${HAND}</div>
      <header class="bar" hidden>
        <button class="round back" aria-label="Back to the dogs">${BACK}</button>
        <button class="round mute"></button>
      </header>
      <p class="note" role="alert" hidden></p>
      <section class="card" aria-label="It wagged!" hidden>
        <h2></h2>
        <div><button class="again">Again</button><button class="another">Another dog</button></div>
      </section>
      <main class="home">
        <button class="round mute"></button>
        <h1><img src="${import.meta.env.BASE_URL}assets/ui/logo.webp" alt="Can I Pet That Dawg?" width="1200" height="600"></h1>
        <p>Choose a dog. Stroke it until its tail wags.</p>
        <ul>${dogs.map((d) => `
          <li><button data-dog="${d.id}" style="--dog:${d.colour}">
            <img src="${portrait(d)}" alt="" width="480" height="480"><span>${d.name}</span>
          </button></li>`).join('')}
        </ul>
      </main>
      <p class="live" aria-live="polite"></p>`)
    this.root = app
    const $ = <T extends HTMLElement>(s: string) => app.querySelector<T>(s)!
    this.card = $('.card')
    this.hand = $('.hand')
    this.standIn = $('.stand-in')
    this.live = $('.live')
    this.note = $('.note')
    this.mute = [...app.querySelectorAll<HTMLButtonElement>('.mute')]
    for (const b of app.querySelectorAll<HTMLButtonElement>('[data-dog]'))
      b.addEventListener('click', () => {
        this.chosen = b
        this.onChoose?.(dogs.find((d) => d.id === b.dataset.dog)!)
      })
    $('.back').addEventListener('click', () => this.onBack?.())
    $('.another').addEventListener('click', () => this.onBack?.())
    $('.again').addEventListener('click', () => this.onAgain?.())
    for (const b of this.mute) b.addEventListener('click', () => this.onMute?.())
    addEventListener('keydown', (e) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey) return
      if (e.key === 'Escape') this.onBack?.()
      else if (e.key === 'm' || e.key === 'M') this.onMute?.()
    })
  }

  home() {
    this.show('home')
    this.root.style.removeProperty('--dog')
    this.live.textContent = ''
    this.chosen?.focus({ preventScroll: true })
  }

  /** The dog's portrait stands in until its model has loaded. */
  loading(breed: Breed) {
    this.show('play')
    this.root.style.setProperty('--dog', breed.colour)
    this.standIn.src = portrait(breed)
    this.standIn.hidden = false
    this.standIn.classList.remove('gone')
    ;(document.activeElement as HTMLElement | null)?.blur()
  }

  ready() {
    this.standIn.classList.add('gone')
  }

  failed(breed: Breed) {
    this.standIn.hidden = true
    this.note.textContent = `The ${breed.name.toLowerCase()} couldn't come out. Check your connection, then try again.`
    this.note.hidden = false
  }

  stage(breed: Breed, stage: number) {
    this.live.textContent = say[stage](breed.name.toLowerCase())
  }

  /** `focus` is for keyboard players: Enter then plays again, and the arrow keys still stroke. */
  wagged(breed: Breed, focus: boolean) {
    this.card.querySelector('h2')!.textContent = `Good ${breed.name}!`
    this.card.hidden = false
    if (focus) this.card.querySelector<HTMLElement>('.again')!.focus()
  }

  playing() {
    this.card.hidden = true
  }

  private show(screen: 'home' | 'play') {
    this.root.dataset.screen = screen
    this.root.querySelector<HTMLElement>('.home')!.hidden = screen !== 'home'
    this.root.querySelector<HTMLElement>('.bar')!.hidden = screen !== 'play'
    this.card.hidden = this.note.hidden = this.standIn.hidden = this.hand.hidden = true
  }

  setMuted(muted: boolean) {
    for (const b of this.mute) {
      b.innerHTML = muted ? QUIET : LOUD
      b.setAttribute('aria-label', muted ? 'Turn sound on' : 'Turn sound off')
    }
  }

  /** The drawn hand, for the mouse and the keyboard. */
  moveHand(x: number, y: number, shown: boolean, pressed: boolean) {
    this.hand.hidden = !shown
    this.hand.style.translate = `${x}px ${y}px`
    this.hand.classList.toggle('pressed', pressed)
  }

  heart(x: number, y: number) {
    const h = document.createElement('i')
    h.className = 'heart'
    h.style.cssText = `left:${x + (Math.random() - 0.5) * 60}px;top:${y - 20}px;--drift:${(Math.random() - 0.5) * 70}px;--size:${18 + Math.random() * 18}px`
    h.addEventListener('animationend', () => h.remove())
    this.root.append(h)
  }
}

const portrait = (d: Breed) => `${import.meta.env.BASE_URL}assets/img/${d.id}.webp`
