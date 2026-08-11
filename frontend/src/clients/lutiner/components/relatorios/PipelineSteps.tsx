import { Check, Loader2, X } from "lucide-react";
import type { JobStatus } from "@/core/types/api";
import { cn } from "@/core/lib/cn";

/** As três etapas da automação, na ordem em que o job as reporta (status.etapa). */
const PASSOS = [
  { chave: "etl", rotulo: "Planilhas padrão", detalhe: "Regenera os 19 CSVs (ETL)" },
  { chave: "gerador", rotulo: "Excel de resultado", detalhe: "Resultado matriz.xlsx validado" },
  { chave: "pdf", rotulo: "PDF", detalhe: "Exporta as abas de Resultado" },
] as const;

type EstadoPasso = "pendente" | "ativo" | "concluido" | "erro";

function estadoDoPasso(i: number, status: JobStatus | null): EstadoPasso {
  if (!status || status.estado === "idle") return "pendente";
  const atual = PASSOS.findIndex((p) => p.chave === status.etapa);
  if (status.estado === "done") return "concluido";
  if (status.estado === "error") {
    if (atual === -1) return i === 0 ? "erro" : "pendente";
    if (i < atual) return "concluido";
    return i === atual ? "erro" : "pendente";
  }
  // running
  if (atual === -1) return i === 0 ? "ativo" : "pendente";
  if (i < atual) return "concluido";
  return i === atual ? "ativo" : "pendente";
}

/** Marcador tonal (sem preenchimento sólido) — contraste garantido em claro e escuro. */
function Marcador({ estado, numero }: { estado: EstadoPasso; numero: number }) {
  const base =
    "flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold";
  if (estado === "concluido")
    return (
      <div className={cn(base, "bg-primary/10 text-primary-dark ring-1 ring-primary/50")}>
        <Check className="h-4 w-4" aria-hidden />
      </div>
    );
  if (estado === "ativo")
    return (
      <div className={cn(base, "bg-primary/10 text-primary-dark ring-2 ring-primary")}>
        <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
      </div>
    );
  if (estado === "erro")
    return (
      <div className={cn(base, "bg-bad/10 text-bad ring-2 ring-bad")}>
        <X className="h-4 w-4" aria-hidden />
      </div>
    );
  return <div className={cn(base, "border border-border text-muted-foreground")}>{numero}</div>;
}

/** Pipeline visual do fechamento: ETL → Excel → PDF, refletindo o estado do job. */
export function PipelineSteps({ status }: { status: JobStatus | null }) {
  return (
    <ol className="flex flex-col gap-4 sm:flex-row sm:gap-3">
      {PASSOS.map((p, i) => {
        const estado = estadoDoPasso(i, status);
        return (
          <li
            key={p.chave}
            className="flex flex-1 items-start gap-3 sm:flex-col sm:items-stretch sm:gap-2"
          >
            <div className="flex items-center gap-3">
              <Marcador estado={estado} numero={i + 1} />
              {i < PASSOS.length - 1 && (
                <span
                  className={cn(
                    "hidden h-px flex-1 sm:block",
                    estado === "concluido" ? "bg-primary/50" : "bg-border",
                  )}
                  aria-hidden
                />
              )}
            </div>
            <div className="min-w-0">
              <div
                className={cn(
                  "text-sm font-medium",
                  estado === "pendente" ? "text-muted-foreground" : "text-foreground",
                )}
              >
                {p.rotulo}
              </div>
              <div className="text-xs text-muted-foreground">{p.detalhe}</div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
