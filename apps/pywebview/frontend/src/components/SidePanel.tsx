import { Crosshair, Pause, Play, Settings, Square } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import type { Dimensions } from "@/lib/data";
import { cn } from "@/lib/utils";
import { progressOf, sampleIndex, useStore, type Phase } from "@/store";
import { AnimatedNumber, formatNumber } from "./AnimatedNumber";

const PHASE_LABEL: Record<Phase, string> = {
  idle: "Idle",
  scanning: "Scanning",
  paused: "Paused",
  processing: "Processing",
  completed: "Completed",
};

function Row({ label, unit, children, tone = "default" }: { label: string; unit: string; children: ReactNode; tone?: "default" | "muted" | "none" }) {
  return (
    <div className="flex h-[26px] items-center text-xs">
      <span className="flex-1 text-muted-foreground">{label}</span>
      <span
        className={cn(
          "font-mono tabular transition-colors duration-300",
          tone === "default" && "text-foreground",
          tone === "muted" && "text-muted-foreground",
          tone === "none" && "text-subtle",
        )}
      >
        {children}
      </span>
      <span className="w-7 pl-1.5 font-mono text-2xs text-subtle">{unit}</span>
    </div>
  );
}

const RESULT_ROWS: { key: keyof Dimensions; label: string; unit: string; signed?: boolean }[] = [
  { key: "length", label: "Length", unit: "mm" },
  { key: "width", label: "Width", unit: "mm" },
  { key: "height", label: "Height", unit: "mm" },
  { key: "x", label: "Position X", unit: "mm", signed: true },
  { key: "y", label: "Position Y", unit: "mm", signed: true },
  { key: "orientation", label: "Orientation", unit: "°" },
];

function Results() {
  const data = useStore((s) => s.data)!;
  const phase = useStore((s) => s.phase);
  const pct = useStore((s) => Math.floor(progressOf(s) * 100));
  const final = phase === "completed";
  const est: Dimensions | null =
    phase === "scanning" || phase === "paused" || phase === "processing" ? data.estimates[Math.min(100, pct)] : null;
  const values = final ? data.result.dimensions : est;
  return (
    <div className="py-2">
      {RESULT_ROWS.map((r) => (
        <Row key={r.key} label={r.label} unit={r.unit} tone={!values ? "none" : final ? "default" : "muted"}>
          {values ? <AnimatedNumber value={values[r.key]} signed={r.signed} duration={final ? 0.7 : 0.25} /> : "—"}
        </Row>
      ))}
    </div>
  );
}

function Live() {
  const data = useStore((s) => s.data)!;
  const phase = useStore((s) => s.phase);
  const progress = useStore((s) => progressOf(s));
  const angle = useStore((s) => s.angle);
  const i = useStore((s) => sampleIndex(s));
  const live = i >= 0 && phase !== "idle";
  const minStrength = useStore((s) => s.settings.minStrength);
  const reading = (d: number, strength: number) => (strength < minStrength ? "—" : formatNumber(d));
  return (
    <div className="py-2">
      <div className="flex h-[26px] items-center text-xs">
        <AnimatePresence mode="wait" initial={false}>
          <motion.span
            key={phase}
            className="flex-1 text-muted-foreground"
            initial={{ opacity: 0, y: 3 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -3 }}
            transition={{ duration: 0.15 }}
          >
            {PHASE_LABEL[phase]}
          </motion.span>
        </AnimatePresence>
        <span className="font-mono tabular text-foreground">{Math.floor(progress * 100)}</span>
        <span className="w-7 pl-1.5 font-mono text-2xs text-subtle">%</span>
      </div>
      <Progress
        value={progress * 100}
        className="mt-1 mb-2.5"
        indicatorClassName={cn(phase === "processing" && "animate-pulse", phase === "completed" && "bg-foreground/70")}
      />
      <Row label="Platform" unit="°" tone={phase === "idle" && angle === 0 ? "none" : "default"}>
        {formatNumber(angle % 360)}
      </Row>
      <Row label="Horizontal" unit="mm" tone={live ? "default" : "none"}>
        {live ? reading(data.samples.h[i], data.samples.hs[i]) : "—"}
      </Row>
      <Row label="Vertical" unit="mm" tone={live ? "default" : "none"}>
        {live ? reading(data.samples.v[i], data.samples.vs[i]) : "—"}
      </Row>
    </div>
  );
}

function Controls() {
  const phase = useStore((s) => s.phase);
  const { primary, stop, set } = useStore.getState();
  const running = phase === "scanning" || phase === "paused" || phase === "processing";
  const label = phase === "scanning" ? "Pause" : phase === "paused" ? "Resume" : "Start";
  const Icon = phase === "scanning" ? Pause : Play;
  return (
    <div className="flex flex-col gap-2 pt-3">
      <div className="flex gap-2">
        <Button className="flex-1" onClick={primary} disabled={phase === "processing"}>
          <AnimatePresence mode="wait" initial={false}>
            <motion.span
              key={label}
              className="flex items-center gap-1.5"
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.12 }}
            >
              <Icon className="size-3.5" fill="currentColor" strokeWidth={0} />
              {label}
            </motion.span>
          </AnimatePresence>
        </Button>
        <Button variant="outline" className="flex-1" onClick={stop} disabled={!running}>
          <Square className="size-3" fill="currentColor" strokeWidth={0} />
          Stop
        </Button>
      </div>
      <Button variant="outline" onClick={() => set({ calibrationOpen: true })} disabled={running}>
        <Crosshair strokeWidth={1.75} />
        Calibrate
      </Button>
    </div>
  );
}

export function SidePanel() {
  const port = useStore((s) => s.settings.port);
  const set = useStore((s) => s.set);
  return (
    <aside className="flex w-[264px] shrink-0 flex-col border-l border-border bg-background px-4 pt-2.5 pb-4">
      <div className="flex h-8 items-center gap-2 text-xs">
        <span className="size-1.5 rounded-full bg-accent" />
        <span className="text-foreground">Connected</span>
        <span className="font-mono text-2xs text-subtle">{port.replace("/dev/", "")}</span>
        <Button variant="ghost" size="icon" className="ml-auto -mr-1.5" aria-label="Settings" onClick={() => set({ settingsOpen: true })}>
          <Settings strokeWidth={1.75} />
        </Button>
      </div>
      <Separator className="mt-2" />
      <Results />
      <Separator />
      <Live />
      <div className="flex-1" />
      <Controls />
    </aside>
  );
}
