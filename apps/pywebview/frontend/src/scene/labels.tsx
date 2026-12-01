/** Screen-space dimension labels. The scene projects the 3D anchors every
 *  frame and writes the result straight into these elements (no re-render). */
export const labelEls: (HTMLDivElement | null)[] = [];

export function DimensionLabels({ texts }: { texts: string[] }) {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      {texts.map((t, i) => (
        <div
          key={i}
          ref={(el) => {
            labelEls[i] = el;
          }}
          className="absolute top-0 left-0 rounded-sm bg-viewport/80 px-1 font-mono text-2xs whitespace-nowrap text-foreground will-change-transform"
          style={{ opacity: 0 }}
        >
          {t}
        </div>
      ))}
    </div>
  );
}
