import tokensJson from "@shared/design-tokens.json";

export type Vec3 = [number, number, number];
export interface Box { center: Vec3; size: Vec3; name?: string }
export interface Dimensions { length: number; width: number; height: number; x: number; y: number; orientation: number }

export interface Config {
  object: Dimensions;
  platform: { diameter: number; thickness: number; hubRadius: number; floorZ: number };
  scan: { rpm: number; range: number; duration: number; rate: number; processing: number };
  sensors: Record<"horizontal" | "vertical", { origin: Vec3; direction: Vec3; body: Box }>;
  frame: Box[];
  calibration: {
    referenceHorizontal: number; referenceVertical: number; rawHorizontal: number; rawVertical: number;
    offsetHorizontal: number; offsetVertical: number; residual: number; duration: number;
  };
  settings: {
    port: string; ports: string[]; baud: number; bauds: number[]; rpm: number; rpms: number[];
    rate: number; rates: number[]; minStrength: number; theme: "dark" | "light";
  };
}
export interface Samples { t: number[]; angle: number[]; h: number[]; v: number[]; hs: number[]; vs: number[]; valid: number[] }
export interface Result { dimensions: Dimensions; model: { center: Vec3; size: Vec3; orientation: number }; boundingBox: { center: Vec3; size: Vec3; orientation: number } }

export interface MockData {
  config: Config;
  samples: Samples;
  cloud: [number, number, number, number][];
  result: Result;
  estimates: (Dimensions | null)[];
  flags?: { fps?: boolean };
}

export const tokens = tokensJson;
export type ThemeName = "dark" | "light";
export type SceneColors = (typeof tokensJson)["themes"]["dark"]["scene"];

declare global {
  interface Window {
    pywebview?: { api: { get_data: () => Promise<MockData>; report_fps: (fps: number) => Promise<void> } };
  }
}

/** Mock data is served by the Python host through the pywebview bridge; the
 *  bundled copy is used when the page runs in a plain browser (vite dev). */
export async function loadData(): Promise<MockData> {
  const bridge = await waitForBridge(1500);
  if (bridge) return bridge.api.get_data();
  const [config, samples, cloud, result, estimates] = await Promise.all([
    import("@shared/mock-data/config.json"),
    import("@shared/mock-data/samples.json"),
    import("@shared/mock-data/cloud.json"),
    import("@shared/mock-data/result.json"),
    import("@shared/mock-data/estimates.json"),
  ]);
  return {
    config: config.default as unknown as Config,
    samples: samples.default as Samples,
    cloud: cloud.default as MockData["cloud"],
    result: result.default as unknown as Result,
    estimates: estimates.default as MockData["estimates"],
  };
}

function waitForBridge(timeout: number): Promise<Window["pywebview"] | null> {
  if (window.pywebview?.api) return Promise.resolve(window.pywebview);
  return new Promise((resolve) => {
    const done = () => resolve(window.pywebview ?? null);
    window.addEventListener("pywebviewready", done, { once: true });
    setTimeout(() => resolve(window.pywebview?.api ? window.pywebview : null), timeout);
  });
}
