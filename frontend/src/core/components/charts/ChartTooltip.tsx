import { fmtBRL, fmtPct } from "@/core/lib/format";

interface Item {
  nome: string;
  valor: number;
  cor?: string;
  formato?: "brl" | "pct";
}

/** Tooltip HTML padrão dos gráficos — texto sempre em cores de tinta. */
export function ChartTooltipBox({ titulo, itens }: { titulo?: string; itens: Item[] }) {
  return (
    <div className="rounded border border-border bg-card px-3 py-2 text-xs shadow-md">
      {titulo && <div className="mb-1 font-semibold text-foreground">{titulo}</div>}
      {itens.map((item) => (
        <div key={item.nome} className="flex items-center gap-2 py-0.5">
          {item.cor && (
            <span
              className="inline-block h-2.5 w-2.5 rounded-sm"
              style={{ background: item.cor }}
              aria-hidden
            />
          )}
          <span className="text-muted-foreground">{item.nome}</span>
          <span className="ml-auto pl-3 font-medium tabular-nums text-foreground">
            {item.formato === "pct" ? fmtPct(item.valor) : fmtBRL(item.valor)}
          </span>
        </div>
      ))}
    </div>
  );
}
