import * as React from "react";
import { cn } from "@/lib/utils";

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <input
      type={type}
      className={cn(
        "h-8 w-full min-w-0 rounded-md border border-border-strong bg-transparent px-2.5 font-mono text-xs text-foreground outline-none transition-[border-color,box-shadow] duration-150 placeholder:text-subtle focus-visible:border-muted-foreground focus-visible:ring-2 focus-visible:ring-accent-muted",
        className,
      )}
      {...props}
    />
  );
}

export { Input };
