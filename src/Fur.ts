import { Vector3, Vector4, type MeshStandardMaterial } from 'three'

const POINTS = 8

/**
 * The coat reacts to the hand. Around each recent stroke point the locks press flat and slide with the hand, then spring back.
 * Going against the fur lifts them instead, and they take longer to settle.
 */
export class Fur {
  private spots = Array.from({ length: POINTS }, () => new Vector4()) // where, and how strongly: negative is ruffled
  private ways = Array.from({ length: POINTS }, () => new Vector3())
  private next = 0
  private last = new Vector3(Infinity, 0, 0)
  private radius: { value: number }
  private size: number

  /** `size` is the dog's height in metres: the hand is the same size on screen whatever the dog. */
  constructor(coat: MeshStandardMaterial, size: number) {
    this.size = size
    this.radius = { value: size * 0.15 }
    const uniforms = { uSpots: { value: this.spots }, uWays: { value: this.ways }, uRadius: this.radius }
    coat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms)
      const common = `#include <common>
        uniform vec4 uSpots[${POINTS}];
        uniform vec3 uWays[${POINTS}];
        uniform float uRadius;
        varying float vPress;
        varying vec3 vWay;`
      shader.vertexShader = shader.vertexShader.replace('#include <common>', common).replace(
        '#include <skinning_vertex>',
        `#include <skinning_vertex>
        {
          vec3 at = (modelMatrix * vec4(transformed, 1.0)).xyz;
          vec3 up = normalize(mat3(modelMatrix) * objectNormal);
          vec3 push = vec3(0.0);
          vPress = 0.0;
          vWay = vec3(0.0);
          for (int i = 0; i < ${POINTS}; i++) {
            float w = smoothstep(uRadius, 0.0, distance(at, uSpots[i].xyz)) * uSpots[i].w;
            vPress += w;
            vWay += uWays[i] * abs(w);
          }
          vPress = clamp(vPress, -1.0, 1.0);
          vWay = vWay / max(1.0, length(vWay));
          push = vWay * uRadius * 0.09 - up * vPress * uRadius * 0.07;
          transformed += inverse(mat3(modelMatrix)) * push;
        }`,
      )
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', common)
        .replace('#include <color_fragment>', `#include <color_fragment>
          diffuseColor.rgb *= 1.0 - 0.16 * max(vPress, 0.0) + 0.14 * max(-vPress, 0.0);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          normal = normalize(normal - mat3(viewMatrix) * vWay * 0.35 * sign(vPress + 1e-4));`)
    }
    coat.needsUpdate = true
  }

  /** A stroke is passing over `point`, moving `way` (metres a second). */
  touch(point: Vector3, way: Vector3, ruffling: boolean) {
    const speed = way.length()
    if (point.distanceTo(this.last) < this.radius.value * 0.3 || speed < 0.02 * this.size) return
    this.last.copy(point)
    this.next = (this.next + 1) % POINTS
    this.spots[this.next].set(point.x, point.y, point.z, ruffling ? -1 : 0.9)
    this.ways[this.next].copy(way).divideScalar(speed)
  }

  update(dt: number) {
    for (const s of this.spots) s.w *= Math.exp(-dt / (s.w < 0 ? 0.9 : 0.28))
  }
}
