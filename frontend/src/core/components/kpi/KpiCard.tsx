import { TrendingDown, TrendingUp, type LucideIcon } from "lucide-react";
import { Card, CardContent } from "@/core/components/ui/card";
import { Skeleton } from "@/core/components/ui/skeleton";
import { CommentBadge } from "@/core/components/comments/CommentBadge";
import { cn } from "@/core/lib/cn";
import { fmtPct } from "@/core/lib/format";

interface Props {
  rotulo: string;
  valor: string | null;
  /** Delta relativo vs mês anterior (ex.: 0.052) — omitido quando não há base. */
  delta?: number | null;
  Icone: LucideIcon;
  accent?: string; // classe tailwind da barra de destaque
  loading?: boolean;
  /** Âncora de comentários (ver app/comments/contexto.py::VISUAIS). */
  visualId?: string;
}

export function KpiCard({
  rotulo,
  valor,
  delta,
  Icone,
  accent = "bg-primary",
  loading,
  visualId,
}: Props) {
  return (
    <Card className="group relative overflow-hidden">
      <div className={cn("absolute inset-y-0 left-0 w-1", accent)} aria-hidden />
      <CardContent className="pt-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
            {rotulo}
          </span>
          <div className="flex items-center gap-1">
            {visualId && <CommentBadge visualId={visualId} />}
            <Icone className="h-4 w-4 text-muted-foreground" aria-hidden />
          </div>
        </div>
        {loading ? (
          <Skeleton className="mt-2 h-8 w-32" />
        ) : (
          <div className="mt-1 text-2xl font-bold tracking-tight text-foreground">
            {valor ?? "—"}
          </div>
        )}
        {!loading && delta != null && (
          <div
            className={cn(
              "mt-1 flex items-center gap-1 text-xs font-medium",
              delta >= 0 ? "text-good" : "text-bad",
            )}
          >
            {delta >= 0 ? (
              <TrendingUp className="h-3.5 w-3.5" aria-hidden />
            ) : (
              <TrendingDown className="h-3.5 w-3.5" aria-hidden />
            )}
            {fmtPct(Math.abs(delta))} vs mês anterior
          </div>
        )}
      </CardContent>
    </Card>
  );
}
