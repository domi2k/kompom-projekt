import { create } from "zustand";
import type { MockData, ThemeName } from "@/lib/data";

export type Phase = "idle" | "scanning" | "paused" | "processing" | "completed";
export type View = "3d" | "top" | "side";
export type ChartMode = "distance" | "strength";

const HOMING = 0.9; // s, platform returns to 0° after Stop

interface Settings {
  port: string;
  baud: number;
  rpm: number;
  rate: number;
  minStrength: number;
}

interface State {
  data: MockData | null;
  phase: Phase;
  /** scan time in seconds (0..duration) */
  elapsed: number;
  /** platform angle in degrees (display + scene) */
  angle: number;
  processing: number;
  /** performance.now() when the scan completed (drives the reveal animation) */
  completedAt: number;
  homing: { from: number; t: number } | null;

  view: View;
  cameraNonce: number;
  showPoints: boolean;
  showSolid: boolean;
  chartMode: ChartMode;
  chartOpen: boolean;
  chartHeight: number;
  theme: ThemeName;
  settings: Settings;
  settingsOpen: boolean;
  calibrationOpen: boolean;

  setData: (d: MockData) => void;
  primary: () => void;
  stop: () => void;
  tick: (dt: number) => void;
  setView: (v: View) => void;
  resetCamera: () => void;
  set: (patch: Partial<State>) => void;
  setSettings: (patch: Partial<Settings>) => void;
  setTheme: (t: ThemeName) => void;
}

const ease = (t: number) => 1 - Math.pow(1 - t, 3);

export const useStore = create<State>((set, get) => ({
  data: null,
  phase: "idle",
  elapsed: 0,
  angle: 0,
  processing: 0,
  completedAt: 0,
  homing: null,

  view: "3d",
  cameraNonce: 0,
  showPoints: true,
  showSolid: true,
  chartMode: "distance",
  chartOpen: true,
  chartHeight: 176,
  theme: "dark",
  settings: { port: "/dev/ttyUSB0", baud: 115200, rpm: 6, rate: 100, minStrength: 100 },
  settingsOpen: false,
  calibrationOpen: false,

  setData: (data) =>
    set({
      data,
      settings: {
        port: data.config.settings.port,
        baud: data.config.settings.baud,
        rpm: data.config.settings.rpm,
        rate: data.config.settings.rate,
        minStrength: data.config.settings.minStrength,
      },
    }),

  primary: () => {
    const { phase } = get();
    if (phase === "scanning") set({ phase: "paused" });
    else if (phase === "paused") set({ phase: "scanning" });
    else if (phase === "idle" || phase === "completed")
      set({ phase: "scanning", elapsed: 0, angle: 0, processing: 0, homing: null });
  },

  stop: () => {
    const { phase, angle } = get();
    if (phase === "scanning" || phase === "paused" || phase === "processing")
      set({ phase: "idle", elapsed: 0, processing: 0, homing: angle > 0.01 ? { from: angle, t: 0 } : null });
  },

  tick: (dt) => {
    const s = get();
    const scan = s.data?.config.scan;
    if (!scan) return;
    if (s.phase === "scanning") {
      const elapsed = Math.min(scan.duration, s.elapsed + dt);
      const angle = (elapsed / scan.duration) * scan.range;
      if (elapsed >= scan.duration) set({ elapsed, angle, phase: "processing", processing: 0 });
      else set({ elapsed, angle });
    } else if (s.phase === "processing") {
      const processing = s.processing + dt;
      if (processing >= scan.processing) set({ processing, phase: "completed", completedAt: performance.now() });
      else set({ processing });
    } else if (s.homing) {
      const t = Math.min(1, s.homing.t + dt / HOMING);
      set({ angle: s.homing.from * (1 - ease(t)), homing: t >= 1 ? null : { ...s.homing, t } });
    }
  },

  setView: (view) => set((s) => ({ view, cameraNonce: s.cameraNonce + 1 })),
  resetCamera: () => set((s) => ({ view: "3d", cameraNonce: s.cameraNonce + 1 })),
  set: (patch) => set(patch),
  setSettings: (patch) => set((s) => ({ settings: { ...s.settings, ...patch } })),
  setTheme: (theme) => {
    const root = document.documentElement;
    root.classList.add("theme-transition");
    root.classList.toggle("dark", theme === "dark");
    window.setTimeout(() => root.classList.remove("theme-transition"), 320);
    set({ theme });
  },
}));

/** Index of the current sensor sample (or -1 when the sensors are idle). */
export function sampleIndex(s: Pick<State, "phase" | "elapsed" | "data">): number {
  if (!s.data || s.phase === "idle") return -1;
  const n = s.data.samples.t.length;
  return Math.min(n - 1, Math.floor(s.elapsed * s.data.config.scan.rate));
}

export function progressOf(s: Pick<State, "elapsed" | "data" | "phase">): number {
  if (!s.data) return 0;
  if (s.phase === "completed" || s.phase === "processing") return 1;
  return s.elapsed / s.data.config.scan.duration;
}
