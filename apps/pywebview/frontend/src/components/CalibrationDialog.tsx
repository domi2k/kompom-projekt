import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import { useStore } from "@/store";
import { formatNumber } from "./AnimatedNumber";

type CalState = "ready" | "running" | "done";

/** Deterministic jitter shared by all implementations. */
const jitter = (t: number, k: number) => 0.22 * Math.sin(t * 7.3 + k) + 0.12 * Math.sin(t * 13.1 + 2 * k);

export function CalibrationDialog() {
  const open = useStore((s) => s.calibrationOpen);
  const data = useStore((s) => s.data)!;
  const set = useStore((s) => s.set);
  const c = data.config.calibration;
  const [refH, setRefH] = useState(c.referenceHorizontal.toFixed(1));
  const [refV, setRefV] = useState(c.referenceVertical.toFixed(1));
  const [state, setState] = useState<CalState>("ready");
  const [progress, setProgress] = useState(0);
  const [now, setNow] = useState(0);
  const start = useRef(0);

  useEffect(() => {
    if (!open) return;
    let raf = 0;
    const t0 = performance.now();
    const loop = () => {
      const t = (performance.now() - t0) / 1000;
      setNow(t);
      if (start.current) {
        const p = Math.min(1, (performance.now() - start.current) / 1000 / c.duration);
        setProgress(p);
        if (p >= 1) {
          start.current = 0;
          setState("done");
        }
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [open, c.duration]);

  const corrected = state === "done";
  const h = (corrected ? Number(refH) : c.rawHorizontal) + jitter(now, 0) * (corrected ? 0.4 : 1);
  const v = (corrected ? Number(refV) : c.rawVertical) + jitter(now, 1.7) * (corrected ? 0.4 : 1);

  return (
    <Dialog
      open={open}
      onOpenChange={(o) => {
        set({ calibrationOpen: o });
        if (!o && state !== "running") {
          setState("ready");
          setProgress(0);
        }
      }}
      title="Calibration"
    >
      <div className="flex flex-col gap-2">
        {[
          ["Horizontal reference", refH, setRefH],
          ["Vertical reference", refV, setRefV],
        ].map(([label, val, setter]) => (
          <div key={label as string} className="flex h-8 items-center justify-between gap-4">
            <Label>{label as string}</Label>
            <div className="flex w-[132px] items-center gap-1.5">
              <Input value={val as string} disabled={state === "running"} onChange={(e) => (setter as (v: string) => void)(e.target.value)} className="text-right" />
              <span className="w-6 font-mono text-2xs text-subtle">mm</span>
            </div>
          </div>
        ))}
        <Separator className="my-1.5" />
        {[
          ["Horizontal reading", h],
          ["Vertical reading", v],
        ].map(([label, val]) => (
          <div key={label as string} className="flex h-6 items-center justify-between text-xs">
            <span className="text-muted-foreground">{label as string}</span>
            <span className="flex items-center gap-1.5 font-mono tabular text-foreground">
              {formatNumber(val as number)}
              <span className="w-6 text-2xs text-subtle">mm</span>
            </span>
          </div>
        ))}
        <Progress value={progress * 100} className="mt-3" />
        <div className="flex h-6 items-center justify-between font-mono text-2xs text-muted-foreground">
          {state === "done" ? (
            <>
              <span>
                H {formatNumber(c.offsetHorizontal, 1, true)} · V {formatNumber(c.offsetVertical, 1, true)} mm
              </span>
              <span>±{c.residual.toFixed(1)} mm</span>
            </>
          ) : (
            <span>{state === "running" ? `${Math.floor(progress * 100)}%` : ""}</span>
          )}
        </div>
        <Button
          className="mt-1"
          disabled={state === "running"}
          onClick={() => {
            start.current = performance.now();
            setProgress(0);
            setState("running");
          }}
        >
          {state === "running" ? "Calibrating…" : state === "done" ? "Recalibrate" : "Start calibration"}
        </Button>
      </div>
    </Dialog>
  );
}
