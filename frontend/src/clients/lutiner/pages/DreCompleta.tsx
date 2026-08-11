import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Topbar } from "@/core/components/layout/Topbar";
import { FilterBar } from "@/core/components/layout/FilterBar";
import { DreTable } from "@/clients/lutiner/components/dre/DreTable";
import { ChartCard } from "@/core/components/charts/ChartCard";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";
import { CommentBadge } from "@/core/components/comments/CommentBadge";
import { Tabs } from "@/core/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/core/components/ui/card";
import { Skeleton } from "@/core/components/ui/skeleton";
import { useApi } from "@/core/hooks/useApi";
import { useFilters } from "@/core/context/FiltersContext";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { fmtBRLCompact } from "@/core/lib/format";
import type { DepartamentoMargem, DreCompleta as DreCompletaT } from "@/core/types/api";

type Modo = "unidades" | "equipes";

export function DreCompleta() {
  const { params, meta } = useFilters();
  const [modo, setModo] = useState<Modo>("unidades");
  const dre = useApi<DreCompletaT>("/api/dre", params);
  const deptos = useApi<DepartamentoMargem[]>("/api/departamentos/margem", {
    ...params,
    top: 15,
  });
  const cores = useThemeColors();

  return (
    <div>
      <Topbar
        titulo="DRE Completa"
        subtitulo="As 17 linhas do resultado, por unidade ou por equipe"
      />
      <FilterBar />

      <Card className="group">
        <CardHeader className="flex flex-row items-center justify-between">
          <div className="flex items-center gap-2">
            <CardTitle>Demonstração do resultado</CardTitle>
            <CommentBadge visualId="tabela-dre" />
          </div>
          <Tabs<Modo>
            opcoes={[
              { valor: "unidades", rotulo: "Matriz × Filial × Grupo" },
              { valor: "equipes", rotulo: "Por equipe" },
            ]}
            valor={modo}
            onChange={setModo}
          />
        </CardHeader>
        <CardContent>
          {dre.loading ? (
            <Skeleton className="h-[480px] w-full" />
          ) : dre.error ? (
            <div className="py-12 text-center text-sm text-bad">{dre.error}</div>
          ) : (
            dre.data && <DreTable dre={dre.data} modo={modo} meta={meta} />
          )}
        </CardContent>
      </Card>

      <div className="mt-4">
        <ChartCard
          titulo="Margem por departamento (fornecedor)"
          visualId="grafico-departamentos"
          subtitulo="Top 15 por vendas · margem a custo médio (novo insight vs Power BI)"
          loading={deptos.loading}
          error={deptos.error}
          vazio={!deptos.data?.length}
          altura={360}
        >
          {deptos.data && (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={deptos.data}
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
                  width={150}
                />
                <Tooltip
                  cursor={{ fill: cores.grid, opacity: 0.35 }}
                  content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const d = payload[0].payload as DepartamentoMargem;
                    return (
                      <ChartTooltipBox
                        titulo={d.nome}
                        itens={[
                          { nome: "Margem", valor: d.margem },
                          { nome: "Vendas", valor: d.vendas },
                          { nome: "% Margem", valor: d.margemPct ?? 0, formato: "pct" },
                          { nome: "Verba", valor: d.verba },
                        ]}
                      />
                    );
                  }}
                />
                <Bar dataKey="margem" radius={[0, 4, 4, 0]} maxBarSize={16}>
                  {deptos.data.map((d) => (
                    <Cell
                      key={d.idDepartamento}
                      fill={d.margem >= 0 ? cores.chart[0] : cores.bad}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>
    </div>
  );
}
