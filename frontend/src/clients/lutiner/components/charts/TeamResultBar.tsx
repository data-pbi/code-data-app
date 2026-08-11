import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { EquipeResultado } from "@/core/types/api";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { fmtBRLCompact, fmtPct } from "@/core/lib/format";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";

/** Barras horizontais: resultado direto por equipe (positivo bom / negativo ruim). */
export function TeamResultBar({ dados }: { dados: EquipeResultado[] }) {
  const cores = useThemeColors();

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart
        data={dados}
        layout="vertical"
        margin={{ top: 4, right: 56, left: 8, bottom: 0 }}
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
          tick={{ fill: cores.ink, fontSize: 11 }}
          tickLine={false}
          axisLine={{ stroke: cores.grid }}
          width={86}
        />
        <Tooltip
          cursor={{ fill: cores.grid, opacity: 0.35 }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const d = payload[0].payload as EquipeResultado;
            return (
              <ChartTooltipBox
                titulo={`${d.nome} · ${d.canal}`}
                itens={[
                  { nome: "Resultado direto", valor: d.resultadoDireto },
                  { nome: "Vendas", valor: d.vendas },
                  { nome: "Margem", valor: d.margem },
                  { nome: "% Margem", valor: d.margemPct ?? 0, formato: "pct" },
                ]}
              />
            );
          }}
        />
        <Bar dataKey="resultadoDireto" radius={[0, 4, 4, 0]} maxBarSize={22}>
          {dados.map((d) => (
            <Cell
              key={d.idEquipe}
              fill={d.resultadoDireto >= 0 ? cores.primary : cores.bad}
            />
          ))}
          <LabelList
            dataKey="resultadoDireto"
            position="right"
            formatter={(v: number) => fmtBRLCompact(v)}
            style={{ fill: cores.ink, fontSize: 10, fontWeight: 600 }}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
