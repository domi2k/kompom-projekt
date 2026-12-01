import { Box, Grip, RectangleHorizontal, Rotate3d, RotateCcw, SquareDashed, type LucideIcon } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import { useStore, type View } from "@/store";

function ToolButton({ icon: Icon, label, active, onClick }: { icon: LucideIcon; label: string; active?: boolean; onClick: () => void }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button
          aria-label={label}
          aria-pressed={active}
          onClick={onClick}
          className={cn(
            "flex size-7 items-center justify-center rounded-md text-muted-foreground outline-none transition-[background-color,color,transform] duration-150 ease-out-soft hover:bg-hover hover:text-foreground active:scale-95 active:bg-pressed",
            active && "bg-pressed text-foreground hover:bg-pressed",
          )}
        >
          <Icon className="size-3.5" strokeWidth={1.75} />
        </button>
      </TooltipTrigger>
      <TooltipContent side="bottom">{label}</TooltipContent>
    </Tooltip>
  );
}

const VIEWS: { view: View; icon: LucideIcon; label: string }[] = [
  { view: "3d", icon: Rotate3d, label: "3D view" },
  { view: "top", icon: SquareDashed, label: "Top view" },
  { view: "side", icon: RectangleHorizontal, label: "Side view" },
];

export function Toolbar() {
  const view = useStore((s) => s.view);
  const showPoints = useStore((s) => s.showPoints);
  const showSolid = useStore((s) => s.showSolid);
  const { setView, set, resetCamera } = useStore.getState();
  return (
    <div className="absolute top-3 left-3 flex items-center gap-0.5 rounded-lg border border-border bg-popover/90 p-0.5">
      {VIEWS.map((v) => (
        <ToolButton key={v.view} icon={v.icon} label={v.label} active={view === v.view} onClick={() => setView(v.view)} />
      ))}
      <div className="mx-0.5 h-4 w-px bg-border" />
      <ToolButton icon={Grip} label="Point cloud" active={showPoints} onClick={() => set({ showPoints: !showPoints })} />
      <ToolButton icon={Box} label="Solid model" active={showSolid} onClick={() => set({ showSolid: !showSolid })} />
      <div className="mx-0.5 h-4 w-px bg-border" />
      <ToolButton icon={RotateCcw} label="Reset camera" onClick={resetCamera} />
    </div>
  );
}
