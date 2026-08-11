import { cn } from "@/core/lib/cn";
import { ChevronDown } from "lucide-react";
import type { SelectHTMLAttributes } from "react";

interface Props extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
}

/** Select nativo estilizado — leve e acessível por padrão. */
export function Select({ label, className, children, ...props }: Props) {
  return (
    <label className="flex flex-col gap-1 text-xs text-muted-foreground">
      {label}
      <span className="relative inline-flex">
        <select
          className={cn(
            "h-9 appearance-none rounded border border-border bg-card pl-3 pr-8",
            "text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary",
            className,
          )}
          {...props}
        >
          {children}
        </select>
        <ChevronDown
          className="pointer-events-none absolute right-2 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
          aria-hidden
        />
      </span>
    </label>
  );
}
