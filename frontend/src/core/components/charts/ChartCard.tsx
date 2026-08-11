import type { ReactNode } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/core/components/ui/card";
import { Skeleton } from "@/core/components/ui/skeleton";
import { CommentBadge } from "@/core/components/comments/CommentBadge";

interface Props {
  titulo: string;
  subtitulo?: string;
  loading?: boolean;
  error?: string | null;
  vazio?: boolean;
  altura?: number;
  acoes?: ReactNode;
  /** Âncora de comentários (ver app/comments/contexto.py::VISUAIS). */
  visualId?: string;
  children: ReactNode;
}

/** Container padrão de gráfico: título, skeleton, erro e estado vazio. */
export function ChartCard({
  titulo,
  subtitulo,
  loading,
  error,
  vazio,
  altura = 280,
  acoes,
  visualId,
  children,
}: Props) {
  return (
    <Card className="group">
      <CardHeader className="flex flex-row items-start justify-between gap-2">
        <div>
          <CardTitle>{titulo}</CardTitle>
          {subtitulo && (
            <p className="text-xs text-muted-foreground">{subtitulo}</p>
          )}
        </div>
        <div className="flex items-center gap-1">
          {acoes}
          {visualId && <CommentBadge visualId={visualId} />}
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <Skeleton style={{ height: altura }} className="w-full" />
        ) : error ? (
          <div
            style={{ height: altura }}
            className="flex items-center justify-center text-sm text-bad"
          >
            {error}
          </div>
        ) : vazio ? (
          <div
            style={{ height: altura }}
            className="flex items-center justify-center text-sm text-muted-foreground"
          >
            Sem dados para o filtro selecionado.
          </div>
        ) : (
          <div style={{ height: altura }}>{children}</div>
        )}
      </CardContent>
    </Card>
  );
}
