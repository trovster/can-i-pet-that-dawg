# The dog files

Every dog is one GLB in `public/assets/models/<dog>.glb`, built by `scripts/dogs/<dog>.py` in Blender 5.3. The game knows nothing about a breed except its row in `src/dogs.ts`, so every file must follow this specification exactly. `tests/dogs.test.mjs` checks it.

## Space

- Metres, real size. In the GLB: Y up, facing **+Z**, the dog's left is +X. In Blender that is Z up, facing **−Y**, left is +X.
- The origin is on the ground, midway between the four paws. All four paws touch the ground.
- A neutral stand, looking straight ahead, mouth closed, tail relaxed.

## Bones

One armature. Exactly these 32 deforming bones, with this parenting:

```text
root
├── pelvis
│   ├── spine → chest → neck → head
│   │                          ├── jaw → tongue
│   │                          ├── eye_l, eye_r
│   │                          ├── ear_l_1 → ear_l_2
│   │                          └── ear_r_1 → ear_r_2
│   └── tail_1 → tail_2 → tail_3 → tail_4 → tail_5 → tail_6
├── front_l_1 → front_l_2 → front_l_3     (shoulder, elbow, wrist to paw)
├── front_r_1 → front_r_2 → front_r_3
├── hind_l_1 → hind_l_2 → hind_l_3        (hip, knee, hock to paw)
└── hind_r_1 → hind_r_2 → hind_r_3
```

- **The legs hang from `root`, not from `pelvis` or `chest`.** The skin blends smoothly between leg and body over the shoulders and haunches, so the feet stay planted when the body moves a few centimetres.
- `spine` starts at the same place as `pelvis`, so turning one against the other keeps the chest still.
- The tail bones run evenly along the whole tail, however short it is.
- Bone roll doesn't matter: the game rotates bones about the model's own axes.
- Weights: at most four bones a vertex, normalised. No animation clips.

## Meshes and materials

- The dog is skinned to the armature. Material names: `coat` (the body), `eye`, `mouth` (tongue, teeth, gums), and optionally `nose` and `claw`.
- The eyeballs follow `eye_l` and `eye_r` only. The tongue follows `tongue`, and is hidden inside the closed mouth.
- The mouth is a real opening with a dark inside: turning `jaw` down by 25° opens it cleanly.
- Morph targets (shape keys) on the coat mesh, in this order: `blink` (lids fully closed over the eyeballs), `soft` (half-closed, happy eyes, raised cheeks and mouth corners) and `worry` (inner brows up, mouth corners down).

## Zones

Nine simple closed meshes with no material, each parented to one bone and at most 300 triangles. They sit 1–2 cm outside the coat, so a ray hits them before the dog, and overlap slightly so there are no gaps between them.

| Node | Bone | Covers |
| --- | --- | --- |
| `zone_head` | `head` | Forehead, crown and cheeks (not the muzzle) |
| `zone_ears` | `head` | Both ears and their bases: one mesh with two parts |
| `zone_chin` | `head` | Under the jaw and the throat |
| `zone_chest` | `chest` | Front of the chest and ruff, between and in front of the shoulders |
| `zone_back` | `spine` | Top and upper sides, from the shoulders to the hips |
| `zone_rump` | `pelvis` | Hips, top of the haunches and the base of the back |
| `zone_belly` | `spine` | Lower sides and underneath, between the front and hind legs |
| `zone_paws` | `root` | All four lower legs and paws: one mesh with four parts |
| `zone_tail` | `tail_2` | The tail |

## Limits

- 80,000–120,000 triangles, not counting the zones.
- `coat` textures: base colour, normal, and roughness, 2048 × 2048, WebP.
- At most 5 MB after `gltf-transform` compression.
