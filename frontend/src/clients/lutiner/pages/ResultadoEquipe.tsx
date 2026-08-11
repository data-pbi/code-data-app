import { Topbar } from "@/core/components/layout/Topbar";
import { FilterBar } from "@/core/components/layout/FilterBar";
import { ChartCard } from "@/core/components/charts/ChartCard";
import { StackedCostChart } from "@/clients/lutiner/components/charts/StackedCostChart";
import { CommentBadge } from "@/core/components/comments/CommentBadge";
import { UnitColumns } from "@/clients/lutiner/components/charts/UnitColumns";
import { Card, CardContent, CardHeader, CardTitle } from "@/core/components/ui/card";
import { Skeleton } from "@/core/components/ui/skeleton";
import { useApi } from "@/core/hooks/useApi";
import { useFilters } from "@/core/context/FiltersContext";
import { cn } from "@/core/lib/cn";
import { corResultado, fmtBRL, fmtPct } from "@/core/lib/format";
import type { EquipeCustos, EquipeResultado } from "@/core/types/api";

export function ResultadoEquipe() {
  const { params } = useFilters();
  const equipes = useApi<EquipeResultado[]>("/api/equipes/resultado", params);
  const custos = useApi<EquipeCustos[]>("/api/equipes/composicao-custos", params);

  const totais = equipes.data?.reduce(
    (t, e) => ({
      vendas: t.vendas + e.vendas,
      margem: t.margem + e.margem,
      resultadoDireto: t.resultadoDireto + e.resultadoDireto,
    }),
    { vendas: 0, margem: 0, resultadoDireto: 0 },
  );

  return (
    <div>
      <Topbar
        titulo="Resultado por Equipe"
        subtitulo="Composição de resultado e custos por equipe e unidade"
      />
      <FilterBar />

      <Card className="group">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Indicadores por equipe</CardTitle>
          <CommentBadge visualId="tabela-equipes" />
        </CardHeader>
        <CardContent>
          {equipes.loading ? (
            <Skeleton className="h-64 w-full" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="bg-primary-dark text-left text-white dark:bg-muted dark:text-foreground">
                    <th className="rounded-tl px-3 py-2 font-semibold">Equipe</th>
                    <th className="px-3 py-2 text-right font-semibold">Vendas</th>
                    <th className="px-3 py-2 text-right font-semibold">Margem</th>
                    <th className="px-3 py-2 text-right font-semibold">% Margem</th>
                    <th className="rounded-tr px-3 py-2 text-right font-semibold">
                      Resultado Direto
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {equipes.data?.map((e) => (
                    <tr key={e.idEquipe} className="border-b border-border">
                      <td className="px-3 py-1.5 font-medium">{e.nome}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">
                        {fmtBRL(e.vendas)}
                      </td>
                      <td className="px-3 py-1.5 text-right tabular-nums">
                        {fmtBRL(e.margem)}
                      </td>
                      <td className="px-3 py-1.5 text-right tabular-nums text-muted-foreground">
                        {fmtPct(e.margemPct)}
                      </td>
                      <td
                        className={cn(
                          "px-3 py-1.5 text-right font-semibold tabular-nums",
                          corResultado(e.resultadoDireto),
                        )}
                      >
                        {fmtBRL(e.resultadoDireto)}
                      </td>
                    </tr>
                  ))}
                  {totais && (
                    <tr className="bg-muted font-semibold">
                      <td className="px-3 py-2">Total</td>
                      <td className="px-3 py-2 text-right tabular-nums">
                        {fmtBRL(totais.vendas)}
                      </td>
                      <td className="px-3 py-2 text-right tabular-nums">
                        {fmtBRL(totais.margem)}
                      </td>
                      <td className="px-3 py-2 text-right tabular-nums">
                        {fmtPct(totais.vendas ? totais.margem / totais.vendas : null)}
                      </td>
                      <td
                        className={cn(
                          "px-3 py-2 text-right tabular-nums",
                          corResultado(totais.resultadoDireto),
                        )}
                      >
                        {fmtBRL(totais.resultadoDireto)}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard
          titulo="Composição de custos por equipe"
          visualId="grafico-custos-equipe"
          subtitulo="Linhas 8–10, 13–14 e 16 da DRE"
          loading={custos.loading}
          error={custos.error}
          vazio={!custos.data?.length}
          altura={320}
        >
          {custos.data && <StackedCostChart dados={custos.data} />}
        </ChartCard>
        <ChartCard
          titulo="Vendas e margem por equipe"
          visualId="grafico-vendas-margem-equipe"
          loading={equipes.loading}
          error={equipes.error}
          vazio={!equipes.data?.length}
          altura={320}
        >
          {equipes.data && (
            <UnitColumns
              dados={equipes.data.map((e) => ({
                idUnidade: e.idEquipe,
                nome: e.nome,
                vendas: e.vendas,
                margem: e.margem,
                margemPct: e.margemPct,
                resultadoAntesIR: e.resultadoAntesIR,
              }))}
            />
          )}
        </ChartCard>
      </div>
    </div>
  );
}
