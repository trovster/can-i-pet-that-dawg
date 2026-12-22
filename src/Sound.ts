const KEY = 'dawg:muted'
export function readMuted() {
  try { return localStorage.getItem(KEY) === '1' } catch { return false }
}
export function saveMuted(muted: boolean) {
  try { localStorage.setItem(KEY, muted ? '1' : '0') } catch { /* Storage may be disabled. */ }
}

/** Everything the dog and the hand sound like, synthesised: no audio files to load. */
export class Sound {
  private ctx: AudioContext
  private master: GainNode
  private noise: AudioBuffer
  private pink: AudioBuffer
  private brush: { gain: GainNode; filter: BiquadFilterNode }
  private pantIn = 0
  private inhale = false
  /** Pitch of this dog's voice. */
  voice = 1

  /** Must be constructed from a user gesture (tap, click or key) so iOS lets audio start. */
  constructor(muted: boolean) {
    const ctx = (this.ctx = new AudioContext())
    this.master = ctx.createGain()
    this.master.gain.value = muted ? 0 : 0.8
    this.master.connect(ctx.destination)
    this.noise = this.makeNoise(false)
    this.pink = this.makeNoise(true)
    const src = ctx.createBufferSource()
    src.buffer = this.pink
    src.loop = true
    const filter = ctx.createBiquadFilter()
    filter.type = 'bandpass'
    filter.frequency.value = 1400
    filter.Q.value = 0.6
    const gain = ctx.createGain()
    gain.gain.value = 0
    src.connect(filter).connect(gain).connect(this.master)
    src.start()
    this.brush = { gain, filter }
    this.resume()
  }

  /** One buffer of noise made once: white, or pink (Paul Kellet's filter). */
  private makeNoise(pink: boolean) {
    const rate = this.ctx.sampleRate
    const buf = this.ctx.createBuffer(1, rate * 2, rate)
    const data = buf.getChannelData(0)
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0
    for (let i = 0; i < data.length; i++) {
      const w = Math.random() * 2 - 1
      if (!pink) {
        data[i] = w
        continue
      }
      b0 = 0.99886 * b0 + w * 0.0555179
      b1 = 0.99332 * b1 + w * 0.0750759
      b2 = 0.969 * b2 + w * 0.153852
      b3 = 0.8665 * b3 + w * 0.3104856
      b4 = 0.55 * b4 + w * 0.5329522
      b5 = -0.7616 * b5 - w * 0.016898
      data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11
      b6 = w * 0.115926
    }
    return buf
  }

  /** One note: frequency (Hz), start delay and length (s), waveform, volume, optional slide to another frequency. */
  private tone(freq: number, at: number, len: number, type: OscillatorType = 'triangle', vol = 0.12, to?: number, attack = 0.005) {
    if (this.ctx.state !== 'running') return // suspended time stands still: nodes would never reach their stop
    const t = this.ctx.currentTime + at
    const o = this.ctx.createOscillator()
    const gain = this.ctx.createGain()
    o.type = type
    o.frequency.setValueAtTime(freq, t)
    if (to) o.frequency.exponentialRampToValueAtTime(to, t + len)
    gain.gain.setValueAtTime(0, t)
    gain.gain.linearRampToValueAtTime(vol, t + attack)
    gain.gain.exponentialRampToValueAtTime(0.001, t + len)
    o.connect(gain).connect(this.master)
    o.start(t)
    o.stop(t + len + 0.02)
  }

  /** A burst of filtered noise: filter type, start/end cutoff (Hz), Q, delay and length (s), volume. */
  private burst(type: BiquadFilterType, from: number, to: number, q: number, at: number, len: number, vol: number, pink = false, attack = 0.01) {
    if (this.ctx.state !== 'running') return
    const t = this.ctx.currentTime + at
    const src = this.ctx.createBufferSource()
    src.buffer = pink ? this.pink : this.noise
    const filter = this.ctx.createBiquadFilter()
    filter.type = type
    filter.Q.value = q
    filter.frequency.setValueAtTime(from, t)
    filter.frequency.exponentialRampToValueAtTime(to, t + len)
    const gain = this.ctx.createGain()
    gain.gain.setValueAtTime(0, t)
    gain.gain.linearRampToValueAtTime(vol, t + Math.min(attack, len / 2))
    gain.gain.exponentialRampToValueAtTime(0.001, t + len)
    src.connect(filter).connect(gain).connect(this.master)
    src.start(t, Math.random() * 1.5)
    src.stop(t + len + 0.02)
  }

  /** Once a frame: the brush of the hand (0-1 of a quick stroke, rougher against the fur), and panting. */
  update(dt: number, stroke: number, rough: boolean, panting: boolean) {
    const t = this.ctx.currentTime
    this.brush.gain.gain.setTargetAtTime(Math.min(1, stroke) * (rough ? 0.34 : 0.26), t, 0.05)
    this.brush.filter.frequency.setTargetAtTime((rough ? 2300 : 1000) + stroke * 900, t, 0.06)
    if (!panting) return void (this.pantIn = 0.4)
    if ((this.pantIn -= dt) > 0) return
    this.inhale = !this.inhale
    this.pantIn = 0.2
    const f = (this.inhale ? 1900 : 1200) * this.voice ** 0.4
    this.burst('bandpass', f, f * 0.8, 1.6, 0, 0.17, this.inhale ? 0.035 : 0.06, true, 0.05)
  }

  sniff() {
    for (const at of [0, 0.17, 0.32]) this.burst('bandpass', 2200, 3400, 2.2, at, 0.11, 0.09, true, 0.05)
  }

  /** Contented. */
  sigh() {
    this.burst('bandpass', 1100, 420, 1.2, 0, 0.8, 0.13, true, 0.2)
    this.tone(210 * this.voice, 0.05, 0.6, 'sine', 0.035, 140 * this.voice, 0.15)
  }

  grumble() {
    for (let i = 0; i < 7; i++) this.tone((92 + (i % 2) * 9) * this.voice, i * 0.055, 0.075, 'sawtooth', 0.05, 80 * this.voice)
    this.burst('lowpass', 500, 200, 1, 0, 0.42, 0.1, true, 0.08)
  }

  /** The back leg on the floor. */
  thump() {
    this.tone(105, 0, 0.09, 'sine', 0.2, 55)
    this.burst('lowpass', 420, 160, 0.8, 0, 0.06, 0.12, true)
  }

  /** One swing of the tail. */
  swish() {
    this.burst('bandpass', 700, 380, 0.9, 0, 0.13, 0.14, true, 0.04)
    this.tone(140, 0.02, 0.07, 'sine', 0.06, 80)
  }

  woof() {
    const v = this.voice
    for (const at of [0, 0.24]) {
      this.tone(290 * v, at, 0.15, 'sawtooth', 0.09, 160 * v)
      this.tone(430 * v, at, 0.09, 'triangle', 0.08, 220 * v)
      this.burst('bandpass', 950 * v, 420 * v, 3, at, 0.11, 0.16)
    }
  }

  /** The husky has more to say. */
  awoo() {
    const v = this.voice
    this.tone(330 * v, 0, 0.3, 'triangle', 0.07, 560 * v, 0.08)
    this.tone(560 * v, 0.26, 0.9, 'triangle', 0.09, 470 * v, 0.06)
    this.tone(1120 * v, 0.26, 0.85, 'sine', 0.03, 940 * v, 0.06)
    this.tone(470 * v, 1.1, 0.35, 'triangle', 0.06, 300 * v, 0.02)
  }

  click() {
    this.tone(900, 0, 0.05, 'triangle', 0.06, 620)
  }

  /** Ramps the master gain so it doesn't click. */
  setMuted(muted: boolean) {
    this.master.gain.setTargetAtTime(muted ? 0 : 0.8, this.ctx.currentTime, 0.02)
  }

  /** Another gesture: iOS may only let a context run after a tap has ended. */
  resume() {
    if (this.ctx.state !== 'running' && !document.hidden) void this.ctx.resume()
  }

  pause() {
    void this.ctx.suspend()
  }
}
