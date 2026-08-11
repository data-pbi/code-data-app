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
import type { PassoWaterfall } from "@/core/types/api";
import { useThemeColors, type ChartColors } from "@/core/hooks/useThemeColors";
import { fmtBRL, fmtBRLCompact } from "@/core/lib/format";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";

/** Quebra o rótulo em até 2 linhas por largura — nunca corta palavras. */
function quebrarRotulo(texto: string, maxChars = 16): string[] {
  const quebrarEm = (limite: number): string[] => {
    const linhas: string[] = [];
    let atual = "";
    for (const palavra of texto.split(" ")) {
      const tentativa = atual ? `${atual} ${palavra}` : palavra;
      if (tentativa.length > limite && atual) {
        linhas.push(atual);
        atual = palavra;
      } else {
        atual = tentativa;
      }
    }
    if (atual) linhas.push(atual);
    return linhas;
  };
  let linhas = quebrarEm(maxChars);
  // alarga o limite até caber em 2 linhas — evita perder palavras em rótulos
  // maiores do que o previsto (ex.: categorias novas mais longas)
  for (let limite = maxChars; linhas.length > 2 && limite < texto.length; limite += 4) {
    linhas = quebrarEm(limite);
  }
  return linhas;
}

interface TickProps {
  x?: number;
  y?: number;
  payload?: { value: string };
}

/** Tick multi-linha do eixo de categorias — categorias horizontais, sem corte. */
function TickCategoria({ x, y, payload, cores }: TickProps & { cores: ChartColors }) {
  if (x == null || y == null || !payload) return null;
  const linhas = quebrarRotulo(payload.value);
  return (
    <g transform={`translate(${x},${y})`}>
      {linhas.map((linha, i) => (
        <text
          key={i}
          x={0}
          y={0}
          dy={12 + i * 12}
          textAnchor="middle"
          fontSize={10}
          fill={cores.inkMuted}
        >
          {linha}
        </text>
      ))}
    </g>
  );
}

/** Waterfall via barras empilhadas: base transparente acumulada + delta. */
export function WaterfallChart({ passos }: { passos: PassoWaterfall[] }) {
  const cores = useThemeColors();

  let acumulado = 0;
  const dados = passos.map((p) => {
    let base = 0;
    if (p.tipo === "inicial") {
      acumulado = p.valor;
    } else if (p.tipo === "delta") {
      base = acumulado + Math.min(p.valor, 0);
      acumulado += p.valor;
    }
    // total: base 0, barra cheia com o valor final
    const tamanho = p.tipo === "total" ? p.valor : Math.abs(p.valor);
    return { nome: p.nome, tipo: p.tipo, valor: p.valor, base, tamanho };
  });

  const corDe = (tipo: PassoWaterfall["tipo"]) =>
    tipo === "delta" ? cores.wfDecrease : tipo === "total" ? cores.primaryDark : cores.primary;

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={dados} margin={{ top: 24, right: 8, left: 8, bottom: 8 }}>
        <CartesianGrid vertical={false} stroke={cores.grid} strokeDasharray="2 4" />
        <XAxis
          dataKey="nome"
          tick={<TickCategoria cores={cores} />}
          tickLine={false}
          axisLine={{ stroke: cores.grid }}
          interval={0}
          height={34}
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
            const d = payload[0].payload as (typeof dados)[number];
            return (
              <ChartTooltipBox
                titulo={d.nome}
                itens={[{ nome: d.tipo === "delta" ? "Variação" : "Valor", valor: d.valor, cor: corDe(d.tipo) }]}
              />
            );
          }}
        />
        <Bar dataKey="base" stackId="wf" fill="transparent" isAnimationActive={false} />
        <Bar dataKey="tamanho" stackId="wf" radius={[4, 4, 0, 0]} maxBarSize={72}>
          {dados.map((d) => (
            <Cell key={d.nome} fill={corDe(d.tipo)} />
          ))}
          <LabelList
            dataKey="valor"
            position="top"
            formatter={(v: number) => fmtBRLCompact(v)}
            style={{ fill: cores.ink, fontSize: 10, fontWeight: 600 }}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
