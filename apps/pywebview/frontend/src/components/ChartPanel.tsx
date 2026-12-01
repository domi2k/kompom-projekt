import { ChevronDown } from "lucide-react";
import { motion } from "motion/react";
import { useMemo, useRef, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, XAxis, YAxis } from "recharts";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { sampleIndex, useStore, type ChartMode } from "@/store";

const BAR = 36;
const MIN_H = 112;
const MAX_H = 360;
const STEP = 2; // plot every 2nd sample (500 points per series)

const MODES: { mode: ChartMode; label: string }[] = [
  { mode: "distance", label: "Distance" },
  { mode: "strength", label: "Signal strength" },
];

const AXES: Record<ChartMode, { domain: [number, number]; ticks: number[]; unit: string }> = {
  distance: { domain: [0, 300], ticks: [0, 100, 200, 300], unit: "mm" },
  strength: { domain: [0, 3000], ticks: [0, 1000, 2000, 3000], unit: "a.u." },
};
const X_TICKS = [0, 60, 120, 180, 240, 300, 360];

function Segmented() {
  const mode = useStore((s) => s.chartMode);
  const set = useStore((s) => s.set);
  return (
    <div className="flex h-6 items-center rounded-md bg-hover p-0.5">
      {MODES.map((m) => (
        <button
          key={m.mode}
          onClick={() => set({ chartMode: m.mode, chartOpen: true })}
          className={cn(
            "relative h-5 rounded-[4px] px-2 text-2xs outline-none transition-colors duration-150",
            mode === m.mode ? "text-foreground" : "text-muted-foreground hover:text-foreground",
          )}
        >
          {mode === m.mode && (
            <motion.span layoutId="seg" className="absolute inset-0 rounded-[4px] border border-border bg-background" transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }} />
          )}
          <span className="relative">{m.label}</span>
        </button>
      ))}
    </div>
  );
}

function Legend() {
  return (
    <div className="flex items-center gap-3 text-2xs text-muted-foreground">
      <span className="flex items-center gap-1.5">
        <span className="h-px w-3 bg-[var(--chart-h)]" style={{ height: 1.5 }} />
        Horizontal
      </span>
      <span className="flex items-center gap-1.5">
        <span className="h-px w-3 bg-[var(--chart-v)]" style={{ height: 1.5 }} />
        Vertical
      </span>
    </div>
  );
}

function Chart() {
  const data = useStore((s) => s.data)!;
  const mode = useStore((s) => s.chartMode);
  // re-render at ~20 Hz while scanning
  const upto = useStore((s) => {
    const i = sampleIndex(s);
    return i < 0 ? -1 : Math.floor(i / 5) * 5;
  });
  const series = useMemo(() => {
    const { angle, h, v, hs, vs } = data.samples;
    const out = { distance: [] as { a: number; h: number; v: number }[], strength: [] as { a: number; h: number; v: number }[] };
    for (let i = 0; i < angle.length; i += STEP) {
      out.distance.push({ a: angle[i], h: h[i], v: v[i] });
      out.strength.push({ a: angle[i], h: hs[i], v: vs[i] });
    }
    return out;
  }, [data]);
  const rows = upto < 0 ? [] : series[mode].slice(0, Math.floor(upto / STEP) + 1);
  const axis = AXES[mode];
  const tick = { fontSize: 10, fill: "var(--subtle)", fontFamily: "Geist Mono" };
  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={rows} margin={{ top: 6, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--chart-grid)" strokeWidth={1} />
        <XAxis
          dataKey="a"
          type="number"
          domain={[0, 360]}
          ticks={X_TICKS}
          tickFormatter={(v: number) => `${v}°`}
          tick={tick}
          tickLine={false}
          axisLine={{ stroke: "var(--border-strong)" }}
          height={18}
        />
        <YAxis
          type="number"
          domain={axis.domain}
          ticks={axis.ticks}
          allowDataOverflow
          tick={tick}
          tickLine={false}
          axisLine={false}
          width={52}
          tickFormatter={(v: number) => (v === axis.ticks[axis.ticks.length - 1] ? `${v} ${axis.unit}` : `${v}`)}
        />
        <Line dataKey="h" stroke="var(--chart-h)" strokeWidth={1.25} dot={false} isAnimationActive={false} />
        <Line dataKey="v" stroke="var(--chart-v)" strokeWidth={1.25} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ChartPanel() {
  const open = useStore((s) => s.chartOpen);
  const height = useStore((s) => s.chartHeight);
  const set = useStore((s) => s.set);
  const [dragging, setDragging] = useState(false);
  const drag = useRef<{ y: number; h: number } | null>(null);

  const onPointerDown = (e: React.PointerEvent) => {
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
    drag.current = { y: e.clientY, h: open ? height : BAR };
    setDragging(true);
  };
  const onPointerMove = (e: React.PointerEvent) => {
    if (!drag.current) return;
    const h = Math.round(drag.current.h - (e.clientY - drag.current.y));
    if (h < MIN_H - 40) set({ chartOpen: false });
    else set({ chartOpen: true, chartHeight: Math.min(MAX_H, Math.max(MIN_H, h)) });
  };
  const onPointerUp = () => {
    drag.current = null;
    setDragging(false);
  };

  return (
    <motion.section
      className="relative shrink-0 overflow-hidden border-t border-border bg-background"
      animate={{ height: open ? height : BAR }}
      initial={false}
      transition={dragging ? { duration: 0 } : { duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
    >
      <div
        className="group absolute top-0 right-0 left-0 z-10 h-[6px] cursor-row-resize"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onDoubleClick={() => set({ chartOpen: !open })}
      >
        <div className={cn("h-px w-full bg-accent opacity-0 transition-opacity duration-150 group-hover:opacity-60", dragging && "opacity-80")} />
      </div>
      <div className="flex h-9 items-center gap-4 pr-2 pl-3">
        <Segmented />
        <Legend />
        <Button variant="ghost" size="icon" className="ml-auto" aria-label={open ? "Collapse" : "Expand"} onClick={() => set({ chartOpen: !open })}>
          <motion.span animate={{ rotate: open ? 0 : 180 }} transition={{ duration: 0.25 }} className="flex">
            <ChevronDown strokeWidth={1.75} />
          </motion.span>
        </Button>
      </div>
      <div className="absolute inset-x-0 top-9 bottom-2 overflow-hidden pr-1">
        <Chart />
      </div>
    </motion.section>
  );
}
