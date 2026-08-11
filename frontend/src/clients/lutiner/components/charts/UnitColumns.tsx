import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { UnidadeVendasMargem } from "@/core/types/api";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { fmtBRLCompact } from "@/core/lib/format";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";

/** Vendas × Margem por unidade (colunas agrupadas, identidade fixa de cor). */
export function UnitColumns({ dados }: { dados: UnidadeVendasMargem[] }) {
  const cores = useThemeColors();
  const [corVendas, corMargem] = cores.chart;

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={dados} margin={{ top: 20, right: 8, left: 8, bottom: 0 }} barGap={2}>
        <CartesianGrid vertical={false} stroke={cores.grid} strokeDasharray="2 4" />
        <XAxis
          dataKey="nome"
          tick={{ fill: cores.ink, fontSize: 11 }}
          tickLine={false}
          axisLine={{ stroke: cores.grid }}
        />
        <YAxis
          tickFormatter={(v: number) => fmtBRLCompact(v)}
          tick={{ fill: cores.inkMuted, fontSize: 10 }}
          tickLine={false}
          axisLine={false}
          width={70}
        />
        <Tooltip
          cursor={{ fill: cores.grid, opacity: 0.35 }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const d = payload[0].payload as UnidadeVendasMargem;
            return (
              <ChartTooltipBox
                titulo={d.nome}
                itens={[
                  { nome: "Vendas", valor: d.vendas, cor: corVendas },
                  { nome: "Margem", valor: d.margem, cor: corMargem },
                  { nome: "% Margem", valor: d.margemPct ?? 0, formato: "pct" },
                ]}
              />
            );
          }}
        />
        <Legend wrapperStyle={{ fontSize: 11, color: cores.inkMuted }} />
        <Bar name="Vendas" dataKey="vendas" fill={corVendas} radius={[4, 4, 0, 0]} maxBarSize={56}>
          <LabelList
            dataKey="vendas"
            position="top"
            formatter={(v: number) => fmtBRLCompact(v)}
            style={{ fill: cores.ink, fontSize: 10, fontWeight: 600 }}
          />
        </Bar>
        <Bar name="Margem" dataKey="margem" fill={corMargem} radius={[4, 4, 0, 0]} maxBarSize={56}>
          <LabelList
            dataKey="margem"
            position="top"
            formatter={(v: number) => fmtBRLCompact(v)}
            style={{ fill: cores.ink, fontSize: 10, fontWeight: 600 }}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
