import { useFrame, useThree } from "@react-three/fiber";
import { useMemo } from "react";
import * as THREE from "three";
import { tokens } from "@/lib/data";
import { useStore } from "@/store";

const vertex = /* glsl */ `
  attribute float reveal;
  uniform float uAngle;
  uniform float uSize;
  uniform float uPixelRatio;
  varying float vFresh;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
    float age = uAngle - reveal;
    vFresh = 1.0 - clamp(age / 30.0, 0.0, 1.0);
    if (age < 0.0) {
      gl_Position = vec4(2.0, 2.0, 2.0, 1.0); // outside the clip volume
      gl_PointSize = 0.0;
      return;
    }
    gl_PointSize = uSize * uPixelRatio * (1.0 + 0.7 * vFresh);
  }
`;

const fragment = /* glsl */ `
  uniform vec3 uColor;
  uniform float uOpacity;
  varying float vFresh;
  void main() {
    vec2 c = gl_PointCoord - 0.5;
    float d = length(c);
    float a = 1.0 - smoothstep(0.38, 0.5, d);
    if (a <= 0.0) discard;
    vec3 col = mix(uColor, vec3(1.0), vFresh * 0.45);
    gl_FragColor = vec4(col, a * uOpacity * (0.78 + 0.22 * vFresh));
  }
`;

/** Point cloud in platform coordinates. Points are pre-sorted by the angle at
 *  which they are captured; the shader reveals them as the platform turns. */
export function PointCloud() {
  const data = useStore((s) => s.data)!;
  const gl = useThree((s) => s.gl);
  const { geometry, material } = useMemo(() => {
    const n = data.cloud.length;
    const pos = new Float32Array(n * 3);
    const rev = new Float32Array(n);
    data.cloud.forEach(([x, y, z, r], i) => {
      pos.set([x, y, z], i * 3);
      rev[i] = r;
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geometry.setAttribute("reveal", new THREE.BufferAttribute(rev, 1));
    const material = new THREE.ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: fragment,
      transparent: true,
      depthWrite: false,
      uniforms: {
        uAngle: { value: -1 },
        uSize: { value: 2.6 },
        uPixelRatio: { value: gl.getPixelRatio() },
        uColor: { value: new THREE.Color(tokens.themes.dark.scene.points) },
        uOpacity: { value: 1 },
      },
    });
    return { geometry, material };
  }, [data, gl]);

  useFrame((_, dt) => {
    const s = useStore.getState();
    const u = material.uniforms;
    u.uAngle.value =
      s.phase === "idle" ? -1 : s.phase === "processing" || s.phase === "completed" ? 1e4 : s.angle;
    const target = s.showPoints ? (s.phase === "completed" ? 0.55 : 1) : 0;
    u.uOpacity.value += (target - u.uOpacity.value) * Math.min(1, dt * 6);
    (u.uColor.value as THREE.Color).lerp(new THREE.Color(tokens.themes[s.theme].scene.points), Math.min(1, dt * 10));
  });

  return <points geometry={geometry} material={material} renderOrder={3} frustumCulled={false} />;
}
