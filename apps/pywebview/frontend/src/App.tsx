import { useEffect } from "react";
import { CalibrationDialog } from "@/components/CalibrationDialog";
import { ChartPanel } from "@/components/ChartPanel";
import { SettingsDialog } from "@/components/SettingsDialog";
import { SidePanel } from "@/components/SidePanel";
import { Toolbar } from "@/components/Toolbar";
import { TooltipProvider } from "@/components/ui/tooltip";
import { loadData } from "@/lib/data";
import { DimensionLabels } from "@/scene/labels";
import { Scene } from "@/scene/Scene";
import { useStore } from "@/store";

export function App() {
  const ready = useStore((s) => s.data !== null);
  useEffect(() => {
    void loadData().then((d) => {
      useStore.getState().setData(d);
      if (d.config.settings.theme === "light") useStore.getState().setTheme("light");
    });
  }, []);
  const dims = useStore((s) => s.data?.result.dimensions);
  if (!ready || !dims) return null;
  const dimTexts = [dims.length, dims.width, dims.height].map((v) => v.toFixed(1));
  return (
    <TooltipProvider>
      <div className="flex h-full">
        <main className="flex min-w-0 flex-1 flex-col">
          <div className="relative min-h-0 flex-1 bg-viewport">
            <Scene />
            <DimensionLabels texts={dimTexts} />
            <Toolbar />
          </div>
          <ChartPanel />
        </main>
        <SidePanel />
      </div>
      <SettingsDialog />
      <CalibrationDialog />
    </TooltipProvider>
  );
}
