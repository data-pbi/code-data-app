import type { DreCompleta, FiltersMeta } from "@/core/types/api";
import { CommentBadge } from "@/core/components/comments/CommentBadge";
import { cn } from "@/core/lib/cn";
import { fmtBRL, fmtPct } from "@/core/lib/format";

interface Props {
  dre: DreCompleta;
  /** "unidades" = Matriz/Filial/Grupo · "equipes" = uma coluna por equipe. */
  modo: "unidades" | "equipes";
  meta: FiltersMeta | null;
}

function CelulaValor({ v, destaque }: { v: number; destaque: boolean }) {
  return (
    <td
      className={cn(
        "whitespace-nowrap px-3 py-1.5 text-right tabular-nums",
        destaque ? "font-semibold text-foreground" : "text-foreground/90",
        v < 0 && "text-bad",
      )}
    >
      {fmtBRL(v)}
    </td>
  );
}

/** A DRE de 17 linhas — subtotais destacados como no relatório do cliente. */
export function DreTable({ dre, modo, meta }: Props) {
  const equipes = meta?.equipes ?? [];

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="bg-primary-dark text-left text-white dark:bg-muted dark:text-foreground">
            <th className="rounded-tl px-3 py-2 font-semibold">#</th>
            <th className="px-3 py-2 font-semibold">Linha</th>
            <th className="w-8 px-1 py-2">
              <span className="sr-only">Comentários</span>
            </th>
            {modo === "unidades" ? (
              <>
                <th className="px-3 py-2 text-right font-semibold">Matriz</th>
                <th className="px-3 py-2 text-right font-semibold">Filial</th>
                <th className="px-3 py-2 text-right font-semibold">Grupo</th>
                <th className="rounded-tr px-3 py-2 text-right font-semibold">% s/ Vendas</th>
              </>
            ) : (
              equipes.map((e, i) => (
                <th
                  key={e.id}
                  className={cn(
                    "px-3 py-2 text-right font-semibold",
                    i === equipes.length - 1 && "rounded-tr",
                  )}
                >
                  {e.nome}
                </th>
              ))
            )}
          </tr>
        </thead>
        <tbody>
          {dre.linhas.map((linha) => {
            const destaque = linha.tipo === "subtotal";
            return (
              <tr
                key={linha.num}
                className={cn(
                  "group border-b border-border",
                  destaque && "bg-primary/10 dark:bg-primary/15",
                )}
              >
                <td className="px-3 py-1.5 text-muted-foreground">{linha.num}</td>
                <td
                  className={cn(
                    "px-3 py-1.5",
                    destaque ? "font-semibold text-foreground" : "text-foreground/90",
                  )}
                >
                  {linha.nome}
                </td>
                <td className="px-1 py-1.5">
                  <CommentBadge visualId={`dre-linha-${linha.num}`} />
                </td>
                {modo === "unidades" ? (
                  <>
                    <CelulaValor v={linha.valores.matriz} destaque={destaque} />
                    <CelulaValor v={linha.valores.filial} destaque={destaque} />
                    <CelulaValor v={linha.valores.grupo} destaque={destaque} />
                    <td className="px-3 py-1.5 text-right tabular-nums text-muted-foreground">
                      {fmtPct(linha.pctVendasGrupo)}
                    </td>
                  </>
                ) : (
                  equipes.map((e) => (
                    <CelulaValor
                      key={e.id}
                      v={linha.porEquipe[String(e.id)] ?? 0}
                      destaque={destaque}
                    />
                  ))
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
