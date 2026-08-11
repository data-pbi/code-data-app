import {
  CartesianGrid,
  LabelList,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { VendaMensal } from "@/core/types/api";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { fmtBRLCompact } from "@/core/lib/format";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";

/** Evolução mensal de Vendas e Margem. Com um único mês a linha não tem o que
 * ligar, então destacamos os pontos e rotulamos os valores para o gráfico
 * comunicar mesmo com um ponto só. */
export function SalesTrendLine({ dados }: { dados: VendaMensal[] }) {
  const cores = useThemeColors();
  const [corVendas, corMargem] = cores.chart;
  const pontoUnico = dados.length === 1;
  const raio = pontoUnico ? 6 : 4;

  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={dados} margin={{ top: 22, right: 16, left: 8, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke={cores.grid} strokeDasharray="2 4" />
        <XAxis
          dataKey="anoMes"
          tick={{ fill: cores.inkMuted, fontSize: 10 }}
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
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const d = payload[0].payload as VendaMensal;
            return (
              <ChartTooltipBox
                titulo={String(label)}
                itens={[
                  { nome: "Vendas", valor: d.vendas, cor: corVendas },
                  { nome: "Margem", valor: d.margem, cor: corMargem },
                  { nome: "% Margem", valor: d.margemPct ?? 0, formato: "pct" },
                ]}
              />
            );
          }}
        />
        <Legend
          wrapperStyle={{ fontSize: 11, color: cores.inkMuted }}
          iconType="plainline"
        />
        <Line
          name="Vendas"
          dataKey="vendas"
          stroke={corVendas}
          strokeWidth={2}
          dot={{ r: raio, fill: corVendas, strokeWidth: 2, stroke: cores.card }}
          activeDot={{ r: raio + 2, strokeWidth: 2, stroke: cores.card }}
          isAnimationActive={false}
        >
          <LabelList
            dataKey="vendas"
            position="top"
            offset={10}
            fill={cores.ink}
            formatter={(v: number) => fmtBRLCompact(v)}
            style={{ fontSize: 10, fontWeight: 600 }}
          />
        </Line>
        <Line
          name="Margem"
          dataKey="margem"
          stroke={corMargem}
          strokeWidth={2}
          dot={{ r: raio, fill: corMargem, strokeWidth: 2, stroke: cores.card }}
          activeDot={{ r: raio + 2, strokeWidth: 2, stroke: cores.card }}
          isAnimationActive={false}
        >
          <LabelList
            dataKey="margem"
            position="bottom"
            offset={10}
            fill={cores.ink}
            formatter={(v: number) => fmtBRLCompact(v)}
            style={{ fontSize: 10, fontWeight: 600 }}
          />
        </Line>
      </LineChart>
    </ResponsiveContainer>
  );
}
