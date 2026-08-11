import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Topbar } from "@/core/components/layout/Topbar";
import { FilterBar } from "@/core/components/layout/FilterBar";
import { ChartCard } from "@/core/components/charts/ChartCard";
import { ExpenseTreemap } from "@/clients/lutiner/components/charts/ExpenseTreemap";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";
import { CommentBadge } from "@/core/components/comments/CommentBadge";
import { Tabs } from "@/core/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/core/components/ui/card";
import { Skeleton } from "@/core/components/ui/skeleton";
import { useApi } from "@/core/hooks/useApi";
import { useFilters } from "@/core/context/FiltersContext";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { fmtBRL, fmtBRLCompact, fmtPct } from "@/core/lib/format";
import type { DespesaCentroCusto, DespesaConta } from "@/core/types/api";

type Fonte = "fDespesa" | "fDespesaEquipe";

export function Custos() {
  const { params } = useFilters();
  const [fonte, setFonte] = useState<Fonte>("fDespesa");
  const contas = useApi<DespesaConta[]>("/api/despesas/por-conta", { ...params, fonte, top: 30 });
  const centros = useApi<DespesaCentroCusto[]>("/api/despesas/por-centro-custo", params);
  const cores = useThemeColors();
  // a aba troca a origem dos dados: são dois visuais distintos para o comentário
  const sufixoFonte = fonte === "fDespesa" ? "adm" : "equipe";

  return (
    <div>
      <Topbar
        titulo="Custos"
        subtitulo="Análise de despesas por conta e centro de custo"
      />
      <FilterBar />

      <div className="mb-3">
        <Tabs<Fonte>
          opcoes={[
            { valor: "fDespesa", rotulo: "Despesas administrativas" },
            { valor: "fDespesaEquipe", rotulo: "Despesas das equipes" },
          ]}
          valor={fonte}
          onChange={setFonte}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard
          titulo="Mapa de despesas por conta"
          subtitulo="Área proporcional ao valor (top 30)"
          visualId={`grafico-treemap-despesas-${sufixoFonte}`}
          loading={contas.loading}
          error={contas.error}
          vazio={!contas.data?.length}
          altura={360}
        >
          {contas.data && <ExpenseTreemap dados={contas.data} />}
        </ChartCard>

        <ChartCard
          titulo="Despesas por centro de custo"
          visualId="grafico-centro-custo"
          subtitulo="Somente despesas administrativas (fDespesa)"
          loading={centros.loading}
          error={centros.error}
          vazio={!centros.data?.length}
          altura={360}
        >
          {centros.data && (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={centros.data.slice(0, 12)}
                layout="vertical"
                margin={{ top: 4, right: 16, left: 8, bottom: 0 }}
              >
                <CartesianGrid horizontal={false} stroke={cores.grid} strokeDasharray="2 4" />
                <XAxis
                  type="number"
                  tickFormatter={(v: number) => fmtBRLCompact(v)}
                  tick={{ fill: cores.inkMuted, fontSize: 10 }}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="nome"
                  tick={{ fill: cores.ink, fontSize: 10 }}
                  tickLine={false}
                  axisLine={{ stroke: cores.grid }}
                  width={130}
                />
                <Tooltip
                  cursor={{ fill: cores.grid, opacity: 0.35 }}
                  content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const d = payload[0].payload as DespesaCentroCusto;
                    return (
                      <ChartTooltipBox
                        titulo={d.nome}
                        itens={[
                          { nome: "Valor", valor: d.valor },
                          { nome: "% do total", valor: d.pct ?? 0, formato: "pct" },
                        ]}
                      />
                    );
                  }}
                />
                <Bar dataKey="valor" fill={cores.chart[0]} radius={[0, 4, 4, 0]} maxBarSize={18} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>

      <Card className="group mt-4">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Detalhe por conta</CardTitle>
          <CommentBadge visualId={`tabela-despesas-conta-${sufixoFonte}`} />
        </CardHeader>
        <CardContent>
          {contas.loading ? (
            <Skeleton className="h-48 w-full" />
          ) : (
            <div className="max-h-96 overflow-auto">
              <table className="w-full border-collapse text-sm">
                <thead className="sticky top-0">
                  <tr className="bg-primary-dark text-left text-white dark:bg-muted dark:text-foreground">
                    <th className="px-3 py-2 font-semibold">Conta</th>
                    <th className="px-3 py-2 font-semibold">Descrição</th>
                    <th className="px-3 py-2 text-right font-semibold">Valor</th>
                    <th className="px-3 py-2 text-right font-semibold">% do total</th>
                  </tr>
                </thead>
                <tbody>
                  {contas.data?.map((c) => (
                    <tr key={c.idConta} className="border-b border-border">
                      <td className="px-3 py-1.5 text-muted-foreground">{c.idConta}</td>
                      <td className="px-3 py-1.5">{c.descricaoConta}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums">{fmtBRL(c.valor)}</td>
                      <td className="px-3 py-1.5 text-right tabular-nums text-muted-foreground">
                        {fmtPct(c.pct)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
