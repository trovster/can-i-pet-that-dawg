// node scripts/dogs/compress.mjs <dog>: concepts/<dog>/<dog>.raw.glb, as Blender exports it -> public/assets/models/<dog>.glb
import { statSync } from 'node:fs'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions'
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'

const dog = process.argv[2]
const from = `concepts/${dog}/${dog}.raw.glb`, to = `public/assets/models/${dog}.glb`
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder })
const doc = await io.read(from)
// the bones and zones are empty or plain nodes that the game finds by name: keep them all
await doc.transform(dedup(), prune({ keepLeaves: true, keepAttributes: false }), weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10 }))
await io.write(to, doc)
const mb = (f) => (statSync(f).size / 1048576).toFixed(2)
console.log(`${to}: ${mb(from)} MB -> ${mb(to)} MB`)
