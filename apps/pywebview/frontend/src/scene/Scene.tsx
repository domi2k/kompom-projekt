import { CameraControls, GizmoHelper } from "@react-three/drei";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { Vec3 } from "@/lib/data";
import { tokens } from "@/lib/data";
import { sampleIndex, useStore, type View } from "@/store";
import { createMaterials, type Materials } from "./materials";
import { PointCloud } from "./PointCloud";
import { AxisGizmo } from "./AxisGizmo";
import { labelEls } from "./labels";

const DEG = Math.PI / 180;
const ease = (t: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);

/* ---------------------------------------------------------------- camera */
// Scene data is Z-up (mm). three.js is Y-up, so the world group is rotated and
// camera positions are converted with zup().
const zup = ([x, y, z]: Vec3): Vec3 => [x, z, -y];
export const CAMERA = {
  target: tokens.camera.target as Vec3,
  distance: tokens.camera.distance,
  fov: tokens.camera.fov,
  views: tokens.camera.views as Record<View, { az: number; el: number }>,
};

function viewPosition(view: View): Vec3 {
  const { az, el } = CAMERA.views[view];
  const [tx, ty, tz] = CAMERA.target;
  const d = CAMERA.distance;
  return [tx + d * Math.cos(el * DEG) * Math.cos(az * DEG), ty + d * Math.cos(el * DEG) * Math.sin(az * DEG), tz + d * Math.sin(el * DEG)];
}

function CameraRig() {
  const ref = useRef<CameraControls>(null);
  const nonce = useStore((s) => s.cameraNonce);
  const view = useStore((s) => s.view);
  const first = useRef(true);
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const [px, py, pz] = zup(viewPosition(view));
    const [tx, ty, tz] = zup(CAMERA.target);
    void c.setLookAt(px, py, pz, tx, ty, tz, !first.current);
    first.current = false;
  }, [nonce, view]);
  return (
    <CameraControls
      ref={ref}
      makeDefault
      smoothTime={0.28}
      draggingSmoothTime={0.06}
      minDistance={tokens.camera.minDistance}
      maxDistance={tokens.camera.maxDistance}
      dollySpeed={0.6}
    />
  );
}

/* ---------------------------------------------------------------- helpers */
function segments(pairs: Vec3[][]): THREE.BufferGeometry {
  const arr: number[] = [];
  for (const [a, b] of pairs) arr.push(...a, ...b);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(arr, 3));
  return g;
}

function circle(r: number, z: number, n = 96): Vec3[][] {
  const out: Vec3[][] = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const b = ((i + 1) / n) * Math.PI * 2;
    out.push([[r * Math.cos(a), r * Math.sin(a), z], [r * Math.cos(b), r * Math.sin(b), z]]);
  }
  return out;
}

function boxEdges(sx: number, sy: number, sz: number): THREE.BufferGeometry {
  return new THREE.EdgesGeometry(new THREE.BoxGeometry(sx, sy, sz));
}

/* ---------------------------------------------------------------- static station */
function Station({ m }: { m: Materials }) {
  const data = useStore((s) => s.data)!;
  const { platform, frame, sensors } = data.config;
  const R = platform.diameter / 2;
  const grid = useMemo(() => {
    const minor: Vec3[][] = [];
    const major: Vec3[][] = [];
    const z = platform.floorZ;
    for (let v = -300; v <= 400; v += 25) {
      const list = v % 100 === 0 ? major : minor;
      list.push([[v, -300, z], [v, 300, z]]);
    }
    for (let v = -300; v <= 300; v += 25) {
      const list = v % 100 === 0 ? major : minor;
      list.push([[-300, v, z], [400, v, z]]);
    }
    return { minor: segments(minor), major: segments(major) };
  }, [platform.floorZ]);

  return (
    <group>
      <lineSegments geometry={grid.minor} material={m.gridMinor} />
      <lineSegments geometry={grid.major} material={m.gridMajor} />
      {/* hub under the platform */}
      <mesh position={[0, 0, (platform.floorZ - platform.thickness) / 2]} rotation={[Math.PI / 2, 0, 0]} material={m.frame}>
        <cylinderGeometry args={[platform.hubRadius, platform.hubRadius, -platform.floorZ - platform.thickness, 48]} />
      </mesh>
      {frame.map((b) => (
        <mesh key={b.name} position={b.center} material={m.frame}>
          <boxGeometry args={b.size} />
        </mesh>
      ))}
      {(["horizontal", "vertical"] as const).map((k) => {
        const s = sensors[k];
        const lens: Vec3 = [s.origin[0] + s.direction[0] * 0.25, s.origin[1], s.origin[2] + s.direction[2] * 0.25];
        return (
          <group key={k}>
            <mesh position={s.body.center} material={m.sensor}>
              <boxGeometry args={s.body.size} />
            </mesh>
            <mesh position={lens} rotation={k === "horizontal" ? [0, 0, Math.PI / 2] : [Math.PI / 2, 0, 0]} material={m.sensorLens}>
              <cylinderGeometry args={[3.2, 3.2, 0.6, 24]} />
            </mesh>
          </group>
        );
      })}
      <Beams m={m} />
      {/* platform, rotates */}
      <PlatformGroup m={m} R={R} />
    </group>
  );
}

function Beams({ m }: { m: Materials }) {
  const data = useStore((s) => s.data)!;
  const { horizontal: H, vertical: V } = data.config.sensors;
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(12), 3));
    return g;
  }, []);
  const lines = useRef<THREE.LineSegments>(null);
  const dotH = useRef<THREE.Mesh>(null);
  const dotV = useRef<THREE.Mesh>(null);

  useFrame(() => {
    const s = useStore.getState();
    const i = sampleIndex(s);
    const on = (s.phase === "scanning" || s.phase === "paused") && i >= 0;
    lines.current!.visible = on;
    dotH.current!.visible = on;
    dotV.current!.visible = on;
    if (!on) return;
    const h = data.samples.h[i];
    const v = data.samples.v[i];
    const a = geo.getAttribute("position") as THREE.BufferAttribute;
    const he: Vec3 = [H.origin[0] - h, H.origin[1], H.origin[2]];
    const ve: Vec3 = [V.origin[0], V.origin[1], V.origin[2] - v];
    a.setXYZ(0, ...H.origin);
    a.setXYZ(1, ...(h > 0 ? he : H.origin));
    a.setXYZ(2, ...V.origin);
    a.setXYZ(3, ...(v > 0 ? ve : V.origin));
    a.needsUpdate = true;
    dotH.current!.position.set(...he);
    dotV.current!.position.set(...ve);
    dotH.current!.visible = h > 0;
    dotV.current!.visible = v > 0;
  });

  return (
    <group>
      <lineSegments ref={lines} geometry={geo} material={m.beam} frustumCulled={false} />
      <mesh ref={dotH} material={m.beamDot}>
        <sphereGeometry args={[1.8, 12, 12]} />
      </mesh>
      <mesh ref={dotV} material={m.beamDot}>
        <sphereGeometry args={[1.8, 12, 12]} />
      </mesh>
    </group>
  );
}

function PlatformGroup({ m, R }: { m: Materials; R: number }) {
  const data = useStore((s) => s.data)!;
  const ref = useRef<THREE.Group>(null);
  const t = data.config.platform.thickness;
  const marks = useMemo(() => {
    const ticks: Vec3[][] = [];
    for (let d = 0; d < 360; d += 15) {
      const a = d * DEG;
      const len = d % 90 === 0 ? 9 : 4;
      ticks.push([[(R - 2) * Math.cos(a), (R - 2) * Math.sin(a), 0.15], [(R - 2 - len) * Math.cos(a), (R - 2 - len) * Math.sin(a), 0.15]]);
    }
    return segments([...circle(R, 0.15), ...circle(R, -t), ...ticks]);
  }, [R, t]);
  const center = useMemo(() => segments([[[-7, 0, 0.2], [7, 0, 0.2]], [[0, -7, 0.2], [0, 7, 0.2]], ...circle(3, 0.2, 32)]), []);

  useFrame(() => {
    ref.current!.rotation.z = useStore.getState().angle * DEG;
  });

  return (
    <group ref={ref}>
      <mesh position={[0, 0, -t / 2]} rotation={[Math.PI / 2, 0, 0]} material={m.platform}>
        <cylinderGeometry args={[R, R, t, 128]} />
      </mesh>
      <lineSegments geometry={marks} material={m.platformEdge} />
      <lineSegments geometry={center} material={m.platformCenter} />
      <PointCloud />
      <ScannedObject m={m} />
    </group>
  );
}

/* ---------------------------------------------------------------- object + result */
function ScannedObject({ m }: { m: Materials }) {
  const data = useStore((s) => s.data)!;
  const o = data.config.object;
  const bb = data.result.boundingBox;
  const [L, W, H] = [o.length, o.width, o.height];
  const hx = L / 2;
  const hy = W / 2;
  const off = 18;
  const d = off * 0.7;

  const geos = useMemo(() => {
    const edges = boxEdges(L, W, H);
    const bbox = boxEdges(...bb.size);
    const dims = segments([
      // length: along -Y side
      [[-hx, -hy - 3, 0], [-hx, -hy - off - 4, 0]],
      [[hx, -hy - 3, 0], [hx, -hy - off - 4, 0]],
      [[-hx, -hy - off, 0], [hx, -hy - off, 0]],
      [[-hx - 2, -hy - off - 2, 0], [-hx + 2, -hy - off + 2, 0]],
      [[hx - 2, -hy - off - 2, 0], [hx + 2, -hy - off + 2, 0]],
      // width: along +X side
      [[hx + 3, -hy, 0], [hx + off + 4, -hy, 0]],
      [[hx + 3, hy, 0], [hx + off + 4, hy, 0]],
      [[hx + off, -hy, 0], [hx + off, hy, 0]],
      [[hx + off - 2, -hy - 2, 0], [hx + off + 2, -hy + 2, 0]],
      [[hx + off - 2, hy - 2, 0], [hx + off + 2, hy + 2, 0]],
      // height: at the (-X, -Y) corner, offset diagonally
      [[-hx - 2, -hy - 2, H], [-hx - d - 3, -hy - d - 3, H]],
      [[-hx - 2, -hy - 2, 0], [-hx - d - 3, -hy - d - 3, 0]],
      [[-hx - d, -hy - d, 0], [-hx - d, -hy - d, H]],
      [[-hx - d - 2, -hy - d, -2], [-hx - d + 2, -hy - d, 2]],
      [[-hx - d - 2, -hy - d, H - 2], [-hx - d + 2, -hy - d, H + 2]],
    ]);
    const centerMark = segments([[[-6, 0, 0.3], [6, 0, 0.3]], [[0, -6, 0.3], [0, 6, 0.3]], ...circle(3.5, 0.3, 32)]);
    return { edges, bbox, dims, centerMark };
  }, [L, W, H, hx, hy, d, bb.size]);

  const bboxLines = useRef<THREE.LineSegments>(null);
  useEffect(() => {
    bboxLines.current?.computeLineDistances();
  }, [geos]);

  const objectMesh = useRef<THREE.Mesh>(null);
  const objectEdges = useRef<THREE.LineSegments>(null);
  const model = useRef<THREE.Group>(null);
  const resultGroup = useRef<THREE.Group>(null);
  const root = useRef<THREE.Group>(null);
  const camera = useThree((st) => st.camera);
  const size = useThree((st) => st.size);
  const anchors = useMemo(
    () => [new THREE.Vector3(0, -hy - off - 7, 0), new THREE.Vector3(hx + off + 9, 0, 0), new THREE.Vector3(-hx - d - 9, -hy - d - 9, H / 2)],
    [hx, hy, d, H],
  );
  const tmp = useMemo(() => new THREE.Vector3(), []);
  const solidVis = useRef(1);

  useFrame((_, dt) => {
    const s = useStore.getState();
    const done = s.phase === "completed";
    const t = done ? (performance.now() - s.completedAt) / 1000 : 0;
    const eModel = done ? ease(t / 0.7) : 0;
    const eBox = done ? ease((t - 0.15) / 0.6) : 0;
    const eDims = done ? ease((t - 0.35) / 0.6) : 0;
    solidVis.current += ((s.showSolid ? 1 : 0) - solidVis.current) * Math.min(1, dt * 12);
    const sv = solidVis.current;

    // physical object fades out as the reconstructed model grows in
    m.object.opacity = 0.5 * (1 - eModel) * sv;
    m.objectEdge.opacity = 0.75 * (1 - eModel) * sv;
    objectMesh.current!.visible = m.object.opacity > 0.01;
    objectEdges.current!.visible = m.objectEdge.opacity > 0.01;

    model.current!.visible = eModel > 0.001 && sv > 0.01;
    model.current!.scale.z = Math.max(0.001, eModel);
    m.model.opacity = 0.16 * eModel * sv;
    m.modelEdge.opacity = eModel * sv;

    resultGroup.current!.visible = eBox > 0.001;
    m.bbox.opacity = 0.9 * eBox;
    m.dimension.opacity = eDims;
    m.centerMark.opacity = 0.8 * eDims;
    labelEls.forEach((el, i) => {
      if (!el || !anchors[i]) return;
      el.style.opacity = String(eDims);
      if (eDims <= 0) return;
      tmp.copy(anchors[i]).applyMatrix4(root.current!.matrixWorld).project(camera);
      const x = ((tmp.x + 1) / 2) * size.width;
      const y = ((1 - tmp.y) / 2) * size.height;
      el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%)`;
    });
  });

  return (
    <group ref={root} position={[o.x, o.y, 0]} rotation={[0, 0, o.orientation * DEG]}>
      <mesh ref={objectMesh} position={[0, 0, H / 2]} material={m.object} renderOrder={2}>
        <boxGeometry args={[L, W, H]} />
      </mesh>
      <lineSegments ref={objectEdges} position={[0, 0, H / 2]} geometry={geos.edges} material={m.objectEdge} />
      <group ref={model}>
        <mesh position={[0, 0, H / 2]} material={m.model} renderOrder={4}>
          <boxGeometry args={[L, W, H]} />
        </mesh>
        <lineSegments position={[0, 0, H / 2]} geometry={geos.edges} material={m.modelEdge} renderOrder={5} />
      </group>
      <group ref={resultGroup}>
        <lineSegments ref={bboxLines} position={[0, 0, bb.size[2] / 2]} geometry={geos.bbox} material={m.bbox} />
        <lineSegments geometry={geos.dims} material={m.dimension} />
        <lineSegments geometry={geos.centerMark} material={m.centerMark} />
      </group>
    </group>
  );
}

/* ---------------------------------------------------------------- frame loop + theme */
function Driver({ m }: { m: Materials }) {
  const scene = useThree((s) => s.scene);
  const bg = useMemo(() => new THREE.Color(tokens.themes.dark.viewport), []);
  const target = useMemo(() => new THREE.Color(), []);
  useEffect(() => {
    scene.background = bg;
  }, [scene, bg]);
  useFrame((_, dt) => {
    const s = useStore.getState();
    s.tick(Math.min(dt, 0.1));
    const k = Math.min(1, dt * 9);
    m.lerpTheme(s.theme, k);
    bg.lerp(target.set(tokens.themes[s.theme].viewport), k);
  });
  return null;
}

function FpsProbe() {
  const frames = useRef(0);
  const last = useRef(performance.now());
  const flag = useStore((s) => s.data?.flags?.fps);
  const enabled = useMemo(() => flag || new URLSearchParams(location.search).has("fps"), [flag]);
  useFrame(() => {
    if (!enabled) return;
    frames.current++;
    const now = performance.now();
    if (now - last.current >= 2000) {
      const fps = (frames.current * 1000) / (now - last.current);
      frames.current = 0;
      last.current = now;
      void window.pywebview?.api.report_fps(Math.round(fps * 10) / 10);
      console.info(`fps ${fps.toFixed(1)}`);
    }
  });
  return null;
}

export function Scene() {
  const m = useMemo(() => createMaterials(), []);
  return (
    <Canvas
      dpr={[1, 2]}
      gl={{ antialias: true, powerPreference: "high-performance" }}
      camera={{ fov: CAMERA.fov, near: tokens.camera.near, far: tokens.camera.far, position: zup(viewPosition("3d")) }}
      className="!absolute inset-0"
    >
      <Driver m={m} />
      <FpsProbe />
      <hemisphereLight args={["#ffffff", "#50505a", 2.4]} />
      <directionalLight position={zup([260, -380, 520])} intensity={2.6} />
      <directionalLight position={zup([-300, 260, 200])} intensity={0.8} />
      <CameraRig />
      <group rotation={[-Math.PI / 2, 0, 0]}>
        <Station m={m} />
      </group>
      <GizmoHelper alignment="bottom-left" margin={[46, 46]}>
        <AxisGizmo />
      </GizmoHelper>
    </Canvas>
  );
}
