import * as THREE from "three";
import { tokens, type ThemeName } from "@/lib/data";

type SceneKey = keyof (typeof tokens)["themes"]["dark"]["scene"];

const target = (theme: ThemeName, key: SceneKey) => new THREE.Color(tokens.themes[theme].scene[key]);

/** All scene materials are created once and re-colored in place, so a theme
 *  change can be animated by lerping colors instead of rebuilding the scene. */
export function createMaterials() {
  const std = (key: SceneKey, extra: THREE.MeshStandardMaterialParameters = {}) =>
    new THREE.MeshStandardMaterial({ color: target("dark", key), roughness: 0.85, metalness: 0.05, ...extra });
  const line = (key: SceneKey, extra: THREE.LineBasicMaterialParameters = {}) =>
    new THREE.LineBasicMaterial({ color: target("dark", key), ...extra });

  const m = {
    platform: std("platform"),
    platformEdge: line("platformEdge"),
    frame: std("frame", { roughness: 0.6, metalness: 0.25 }),
    sensor: std("sensor", { roughness: 0.5, metalness: 0.2 }),
    sensorLens: new THREE.MeshBasicMaterial({ color: target("dark", "beam") }),
    object: std("object", { transparent: true, opacity: 0.55, depthWrite: false }),
    objectEdge: line("object", { transparent: true, opacity: 0.9 }),
    model: std("model", { transparent: true, opacity: 0.16, depthWrite: false, roughness: 1 }),
    modelEdge: line("model", { transparent: true, opacity: 1 }),
    bbox: new THREE.LineDashedMaterial({ color: target("dark", "bbox"), dashSize: 4, gapSize: 3, transparent: true }),
    dimension: line("dimension", { transparent: true }),
    centerMark: line("dimension", { transparent: true, opacity: 0.7 }),
    platformCenter: line("bbox", { transparent: true, opacity: 0.8 }),
    gridMinor: line("gridMinor"),
    gridMajor: line("gridMajor"),
    beam: line("beam", { transparent: true, opacity: 0.85 }),
    beamDot: new THREE.MeshBasicMaterial({ color: target("dark", "beam") }),
  };

  const keys: Record<keyof typeof m, SceneKey> = {
    platform: "platform",
    platformEdge: "platformEdge",
    frame: "frame",
    sensor: "sensor",
    sensorLens: "beam",
    object: "object",
    objectEdge: "object",
    model: "model",
    modelEdge: "model",
    bbox: "bbox",
    dimension: "dimension",
    centerMark: "dimension",
    platformCenter: "bbox",
    gridMinor: "gridMinor",
    gridMajor: "gridMajor",
    beam: "beam",
    beamDot: "beam",
  };

  const targets: Record<ThemeName, THREE.Color[]> = {
    dark: Object.values(keys).map((k) => target("dark", k)),
    light: Object.values(keys).map((k) => target("light", k)),
  };
  const list = Object.values(m) as (THREE.Material & { color: THREE.Color })[];

  /** Move all colors toward the theme; returns true while still animating. */
  function lerpTheme(theme: ThemeName, k: number) {
    let moving = false;
    list.forEach((mat, i) => {
      const t = targets[theme][i];
      if (Math.abs(mat.color.r - t.r) + Math.abs(mat.color.g - t.g) + Math.abs(mat.color.b - t.b) > 0.002) {
        mat.color.lerp(t, k);
        moving = true;
      } else mat.color.copy(t);
    });
    return moving;
  }

  return { ...m, lerpTheme };
}

export type Materials = ReturnType<typeof createMaterials>;
