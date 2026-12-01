import { animate, motion, useMotionValue, useTransform } from "motion/react";
import { useEffect } from "react";

const MINUS = "−";

export function formatNumber(v: number, decimals = 1, signed = false) {
  const s = Math.abs(v).toFixed(decimals);
  if (!signed) return v < 0 ? MINUS + s : s;
  return (v < 0 ? MINUS : "+") + s;
}

/** Number that tweens to each new value (used for measured values). */
export function AnimatedNumber({ value, decimals = 1, signed = false, duration = 0.6 }: { value: number; decimals?: number; signed?: boolean; duration?: number }) {
  const mv = useMotionValue(value);
  useEffect(() => {
    const c = animate(mv, value, { duration, ease: [0.22, 1, 0.36, 1] });
    return () => c.stop();
  }, [mv, value, duration]);
  const text = useTransform(mv, (v) => formatNumber(v, decimals, signed));
  return <motion.span>{text}</motion.span>;
}
