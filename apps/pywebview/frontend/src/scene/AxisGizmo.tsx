import { useFrame } from "@react-three/fiber";
import { useMemo } from "react";
import * as THREE from "three";
import { tokens } from "@/lib/data";
import { useStore } from "@/store";

// three.js axes for the Z-up scene: X -> +X, Y -> -Z, Z -> +Y
const AXES = [
  { key: "axisX", label: "X", dir: new THREE.Vector3(1, 0, 0) },
  { key: "axisY", label: "Y", dir: new THREE.Vector3(0, 0, -1) },
  { key: "axisZ", label: "Z", dir: new THREE.Vector3(0, 1, 0) },
] as const;

function labelTexture(text: string) {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#ffffff";
  ctx.font = "500 40px 'Geist Mono', monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, 32, 34);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/** Small XYZ triad rendered by drei's GizmoHelper (follows the camera). */
export function AxisGizmo() {
  const items = useMemo(
    () =>
      AXES.map((a) => {
        const geo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), a.dir.clone().multiplyScalar(28)]);
        const line = new THREE.LineBasicMaterial({ color: tokens.themes.dark.scene[a.key] });
        const sprite = new THREE.SpriteMaterial({ map: labelTexture(a.label), color: tokens.themes.dark.scene[a.key], depthTest: false });
        return { ...a, geo, line, sprite, pos: a.dir.clone().multiplyScalar(38) };
      }),
    [],
  );
  useFrame((_, dt) => {
    const theme = useStore.getState().theme;
    const k = Math.min(1, dt * 9);
    for (const it of items) {
      const c = new THREE.Color(tokens.themes[theme].scene[it.key]);
      it.line.color.lerp(c, k);
      it.sprite.color.lerp(c, k);
    }
  });
  return (
    <group>
      {items.map((it) => (
        <group key={it.key}>
          <lineSegments geometry={it.geo} material={it.line} />
          <sprite material={it.sprite} position={it.pos} scale={[18, 18, 1]} />
        </group>
      ))}
    </group>
  );
}
