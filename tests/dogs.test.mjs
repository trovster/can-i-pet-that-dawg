import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { Box3, Mesh, PerspectiveCamera, Raycaster, Vector2 } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { modules } from './harness.mjs'

const { server, result: [{ ZONES }, { dogs }, { frame }] } = await modules(['Mood', 'dogs', 'Scene'])
after(() => server.close())

// docs/dogs.md, as child: parent
const chain = (parent, ...names) => Object.fromEntries(names.map((n, i) => [n, i ? names[i - 1] : parent]))
const BONES = {
  root: null,
  ...chain('root', 'pelvis', 'spine', 'chest', 'neck', 'head', 'jaw', 'tongue'),
  ...chain('head', 'eye_l'), ...chain('head', 'eye_r'),
  ...chain('head', 'ear_l_1', 'ear_l_2'), ...chain('head', 'ear_r_1', 'ear_r_2'),
  ...chain('pelvis', ...[1, 2, 3, 4, 5, 6].map((n) => `tail_${n}`)),
  ...Object.assign({}, ...['front_l', 'front_r', 'hind_l', 'hind_r'].map((leg) => chain('root', ...[1, 2, 3].map((n) => `${leg}_${n}`)))),
}
const HOMES = { head: 'head', ears: 'head', chin: 'head', chest: 'chest', back: 'spine', rump: 'pelvis', belly: 'spine', paws: 'root', tail: 'tail_2' }
const file = (d) => new URL(`../public/assets/models/${d.id}.glb`, import.meta.url)

function read(d) {
  const bytes = readFileSync(file(d)), n = bytes.readUInt32LE(12)
  return { bytes, json: JSON.parse(bytes.subarray(20, 20 + n).toString()), bin: bytes.subarray(20 + n) }
}

/** Loads a dog in Node, which can't decode images: drop the textures first. */
async function load({ json, bin }) {
  const { images, textures, samplers, ...bare } = structuredClone(json)
  bare.materials = bare.materials.map(({ name }) => ({ name }))
  for (const k of ['extensionsUsed', 'extensionsRequired']) bare[k] = bare[k]?.filter((e) => !e.includes('texture'))
  let text = Buffer.from(JSON.stringify(bare))
  text = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, 0x20)])
  const head = Buffer.alloc(20)
  head.write('glTF'); head.writeUInt32LE(2, 4); head.writeUInt32LE(20 + text.length + bin.length, 8); head.writeUInt32LE(text.length, 12); head.write('JSON', 16)
  const all = Buffer.concat([head, text, bin])
  return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(all.buffer.slice(all.byteOffset, all.byteOffset + all.length), '')
}

for (const d of dogs) {
  test(`${d.id}: the file follows docs/dogs.md`, { skip: !existsSync(file(d)) && 'not made yet' }, async () => {
    const dog = read(d), { json } = dog
    const parent = new Map(json.nodes.flatMap((n) => (n.children ?? []).map((c) => [json.nodes[c].name, n.name])))
    const names = new Set(json.nodes.map((n) => n.name))
    for (const [bone, home] of Object.entries(BONES)) {
      assert(names.has(bone), `no bone ${bone}`)
      if (home) assert.equal(parent.get(bone), home, `${bone} should hang from ${home}`)
    }
    for (const z of ZONES) assert.equal(parent.get(`zone_${z}`), HOMES[z], `zone_${z}`)

    let triangles = 0
    for (const n of json.nodes.filter((n) => n.mesh !== undefined && !n.name.startsWith('zone_')))
      for (const p of json.meshes[n.mesh].primitives) triangles += json.accessors[p.indices].count / 3
    assert(triangles >= 50000 && triangles <= 130000, `${triangles} triangles`)
    assert(dog.bytes.length <= 5 * 1024 * 1024, `${(dog.bytes.length / 1048576).toFixed(1)} MB`)

    const material = (n) => json.materials.findIndex((m) => m.name === n)
    for (const n of ['coat', 'eye', 'mouth']) assert(material(n) >= 0, `no ${n} material`)
    const coat = json.meshes.find((m) => m.primitives.some((p) => p.material === material('coat')))
    assert.deepEqual(coat.extras.targetNames, ['blink', 'soft', 'worry'])
  })

  test(`${d.id}: stands on the ground, facing forward, and every zone can be reached`, { skip: !existsSync(file(d)) && 'not made yet' }, async () => {
    const { scene } = await load(read(d))
    scene.updateMatrixWorld(true)
    const box = new Box3(), zones = []
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return
      let n = o
      while (n && !n.name.startsWith('zone_')) n = n.parent
      if (n) (o.name = n.name), zones.push(o)
      else box.expandByObject(o)
    })
    assert(Math.abs(box.min.y) < 0.012, `lowest point is ${box.min.y.toFixed(3)} m`)
    assert(Math.abs(box.min.x + box.max.x) < 0.04, 'off centre')
    const at = (name) => scene.getObjectByName(name).getWorldPosition(scene.position.clone())
    assert(at('head').z > at('pelvis').z, 'faces +Z')
    assert(at('eye_l').x > at('eye_r').x, 'left is +X')

    for (const aspect of [1180 / 820, 390 / 844]) {
      const camera = new PerspectiveCamera(24, aspect, 0.1, 40)
      frame(camera, box)
      camera.updateMatrixWorld(true)
      const ray = new Raycaster(), hits = {}
      for (let y = -0.99; y < 1; y += 0.02) for (let x = -0.99; x < 1; x += 0.02) {
        ray.setFromCamera(new Vector2(x, y), camera)
        const hit = ray.intersectObjects(zones, false)[0]
        if (hit) hits[hit.object.name] = (hits[hit.object.name] ?? 0) + 1
      }
      const seen = Object.values(hits).reduce((a, b) => a + b, 0)
      for (const z of ZONES) assert((hits[`zone_${z}`] ?? 0) / seen > 0.015, `zone_${z} is too small to find: ${JSON.stringify(hits)}`)
      assert(hits[`zone_${d.spot}`] / seen > 0.04, `the spot, ${d.spot}, is too small: ${JSON.stringify(hits)}`)
    }
  })
}
