import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { EquipeCustos } from "@/core/types/api";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { useTheme } from "@/core/context/ThemeContext";
import { fmtBRLCompact } from "@/core/lib/format";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";

/** Séries em ordem fixa (identidade de cor estável em todos os gráficos). */
const SERIES: { chave: keyof EquipeCustos; rotulo: string }[] = [
  { chave: "remuneracaoGestao", rotulo: "Remuneração e Gestão" },
  { chave: "despesasDiretas", rotulo: "Despesas Diretas" },
  { chave: "despesasReembolsaveis", rotulo: "Despesas Reembolsáveis" },
  { chave: "logisticaInterna", rotulo: "Logística Interna" },
  { chave: "logisticaExterna", rotulo: "Logística Externa" },
  { chave: "rateioComercial", rotulo: "Rateio Com/Adm/Fin" },
];

/** Rampa sequencial de teal — mesma linguagem do treemap de despesas em /custos.
 *  Mantém as 6 séries de custo numa família coerente com o relatório (o dourado
 *  fica reservado para "margem"). Interpola do teal claro ao escuro (#1F6B63). */
function rampaTeal(n: number, escuro: boolean): string[] {
  const de = escuro ? [125, 214, 202] : [127, 211, 201]; // teal claro
  const ate = escuro ? [42, 140, 130] : [31, 107, 99]; // teal escuro (#1F6B63)
  return Array.from({ length: n }, (_, i) => {
    const t = n === 1 ? 0 : i / (n - 1);
    const c = de.map((d, k) => Math.round(d + (ate[k] - d) * t));
    return `rgb(${c[0]},${c[1]},${c[2]})`;
  });
}

/** Composição dos custos por equipe (colunas empilhadas, 6 séries). */
export function StackedCostChart({ dados }: { dados: EquipeCustos[] }) {
  const cores = useThemeColors();
  const { tema } = useTheme();
  const paleta = rampaTeal(SERIES.length, tema === "dark");

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={dados} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke={cores.grid} strokeDasharray="2 4" />
        <XAxis
          dataKey="nome"
          tick={{ fill: cores.ink, fontSize: 10 }}
          tickLine={false}
          axisLine={{ stroke: cores.grid }}
          interval={0}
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
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const d = payload[0].payload as EquipeCustos;
            const total = SERIES.reduce((s, sr) => s + (d[sr.chave] as number), 0);
            return (
              <ChartTooltipBox
                titulo={String(label)}
                itens={[
                  ...SERIES.map((sr, i) => ({
                    nome: sr.rotulo,
                    valor: d[sr.chave] as number,
                    cor: paleta[i],
                  })),
                  { nome: "Total de custos", valor: total },
                ]}
              />
            );
          }}
        />
        <Legend wrapperStyle={{ fontSize: 10, color: cores.inkMuted }} />
        {SERIES.map((sr, i) => (
          <Bar
            key={sr.chave}
            name={sr.rotulo}
            dataKey={sr.chave}
            stackId="custos"
            fill={paleta[i]}
            stroke={cores.card}
            strokeWidth={1}
            maxBarSize={48}
            isAnimationActive={false}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}
