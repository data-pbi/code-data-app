import { cn } from "@/core/lib/cn";

interface Props<T extends string> {
  opcoes: { valor: T; rotulo: string }[];
  valor: T;
  onChange: (v: T) => void;
}

export function Tabs<T extends string>({ opcoes, valor, onChange }: Props<T>) {
  return (
    <div className="inline-flex rounded border border-border bg-muted p-0.5" role="tablist">
      {opcoes.map((o) => (
        <button
          key={o.valor}
          role="tab"
          aria-selected={valor === o.valor}
          onClick={() => onChange(o.valor)}
          className={cn(
            "rounded px-3 py-1 text-xs font-medium transition-colors",
            valor === o.valor
              ? "bg-card text-foreground shadow-sm"
              : "text-muted-foreground hover:text-foreground",
          )}
        >
          {o.rotulo}
        </button>
      ))}
    </div>
  );
}
