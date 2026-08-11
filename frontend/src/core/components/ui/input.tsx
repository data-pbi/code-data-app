import { cn } from "@/core/lib/cn";
import { forwardRef, type InputHTMLAttributes } from "react";

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
}

/** Input de texto estilizado, com label opcional. */
export const Input = forwardRef<HTMLInputElement, Props>(
  ({ label, className, id, ...props }, ref) => {
    const campo = (
      <input
        ref={ref}
        id={id}
        className={cn(
          "h-9 w-full rounded border border-border bg-card px-3 text-sm text-foreground",
          "placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary",
          "disabled:opacity-50",
          className,
        )}
        {...props}
      />
    );
    if (!label) return campo;
    return (
      <label htmlFor={id} className="flex flex-col gap-1 text-xs font-medium text-muted-foreground">
        {label}
        {campo}
      </label>
    );
  },
);
Input.displayName = "Input";
