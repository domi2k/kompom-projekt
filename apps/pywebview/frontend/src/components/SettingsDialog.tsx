import type { ReactNode } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { cn } from "@/lib/utils";
import { useStore } from "@/store";

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex h-8 items-center justify-between gap-4">
      <Label>{label}</Label>
      <div className="w-[168px]">{children}</div>
    </div>
  );
}

function Choice<T extends string | number>({ value, options, onChange, format = String }: { value: T; options: T[]; onChange: (v: T) => void; format?: (v: T) => string }) {
  return (
    <Select value={String(value)} onValueChange={(v) => onChange(options.find((o) => String(o) === v) as T)}>
      <SelectTrigger>
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {options.map((o) => (
          <SelectItem key={String(o)} value={String(o)}>
            {format(o)}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

export function SettingsDialog() {
  const open = useStore((s) => s.settingsOpen);
  const settings = useStore((s) => s.settings);
  const theme = useStore((s) => s.theme);
  const data = useStore((s) => s.data)!;
  const { set, setSettings, setTheme } = useStore.getState();
  const o = data.config.settings;
  return (
    <Dialog open={open} onOpenChange={(v) => set({ settingsOpen: v })} title="Settings">
      <div className="flex flex-col gap-2">
        <Field label="Port">
          <Choice value={settings.port} options={o.ports} onChange={(port) => setSettings({ port })} />
        </Field>
        <Field label="Baud rate">
          <Choice value={settings.baud} options={o.bauds} onChange={(baud) => setSettings({ baud })} />
        </Field>
        <Field label="Rotation speed">
          <Choice value={settings.rpm} options={o.rpms} onChange={(rpm) => setSettings({ rpm })} format={(v) => `${v} RPM`} />
        </Field>
        <Field label="Sampling rate">
          <Choice value={settings.rate} options={o.rates} onChange={(rate) => setSettings({ rate })} format={(v) => `${v} Hz`} />
        </Field>
        <Field label="Min. signal strength">
          <Input
            type="number"
            min={0}
            max={65535}
            value={settings.minStrength}
            onChange={(e) => setSettings({ minStrength: Math.max(0, Number(e.target.value) || 0) })}
          />
        </Field>
        <Field label="Theme">
          <div className="flex h-8 rounded-md border border-border-strong p-0.5">
            {(["dark", "light"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTheme(t)}
                className={cn(
                  "flex-1 rounded-[4px] text-xs capitalize outline-none transition-colors duration-150",
                  theme === t ? "bg-pressed text-foreground" : "text-muted-foreground hover:text-foreground",
                )}
              >
                {t}
              </button>
            ))}
          </div>
        </Field>
      </div>
    </Dialog>
  );
}
