// npm run artwork: opens scripts/artwork.html in Google Chrome and saves its pictures to public/assets/. Set CHROME for another browser.
import { spawn } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { createServer } from 'vite'

const chrome = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const server = await (await createServer({ configFile: false, logLevel: 'error', server: { port: 5298 } })).listen()
const profile = mkdtempSync(join(tmpdir(), 'artwork-'))
const browser = spawn(chrome, ['--headless=new', '--remote-debugging-port=9298', `--user-data-dir=${profile}`, '--no-first-run', '--enable-gpu', `${server.resolvedUrls.local[0]}scripts/artwork.html`], { stdio: 'ignore' })
const sleep = (ms) => new Promise((done) => setTimeout(done, ms))
try {
  let page
  for (let i = 0; i < 100 && !page; i++) {
    await sleep(100)
    page = await fetch('http://127.0.0.1:9298/json').then((r) => r.json()).then((all) => all.find((p) => p.type === 'page')).catch(() => null)
  }
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((open) => (ws.onopen = open))
  let id = 0
  const evaluate = (expression) => new Promise((done) => {
    const mine = ++id
    const hear = (e) => {
      const m = JSON.parse(e.data)
      if (m.id !== mine) return
      ws.removeEventListener('message', hear)
      done(m.result.result?.value)
    }
    ws.addEventListener('message', hear)
    ws.send(JSON.stringify({ id: mine, method: 'Runtime.evaluate', params: { expression, returnByValue: true } }))
  })
  let made
  for (let i = 0; i < 450 && !made; i++) {
    await sleep(200)
    made = await evaluate('window.artwork')
  }
  if (!made) throw new Error('The artwork page never finished: open scripts/artwork.html on the dev server to see why.')
  for (const [name, url] of Object.entries(made)) {
    const file = `public/assets/${name}`, data = Buffer.from(url.split(',')[1], 'base64')
    mkdirSync(dirname(file), { recursive: true })
    writeFileSync(file, data)
    console.log(file, `${(data.length / 1024).toFixed(0)} KB`)
  }
  ws.close()
} finally {
  browser.kill()
  await server.close()
  await sleep(300)
  rmSync(profile, { recursive: true, force: true, maxRetries: 5 })
}
