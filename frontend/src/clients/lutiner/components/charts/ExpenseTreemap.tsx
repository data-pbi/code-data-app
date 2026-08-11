import { ResponsiveContainer, Tooltip, Treemap } from "recharts";
import type { DespesaConta } from "@/core/types/api";
import { useThemeColors } from "@/core/hooks/useThemeColors";
import { fmtBRLCompact, fmtPct } from "@/core/lib/format";
import { ChartTooltipBox } from "@/core/components/charts/ChartTooltip";

interface NoTreemap {
  name: string;
  size: number;
  pct: number | null;
  fill: string;
}

/** Interpola do teal claro ao escuro conforme a magnitude (sequencial, 1 matiz). */
function corSequencial(t: number, escuro: boolean): string {
  const de = escuro ? [31, 168, 148] : [111, 201, 191]; // passo claro
  const ate = escuro ? [15, 74, 66] : [31, 107, 99]; // passo escuro (#1F6B63)
  const c = de.map((d, i) => Math.round(d + (ate[i] - d) * t));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}

function Celula(props: any) {
  const { x, y, width, height, name, fill, ink } = props;
  if (width <= 0 || height <= 0) return null;
  const mostraRotulo = width > 72 && height > 26;
  return (
    <g>
      <rect
        x={x + 1}
        y={y + 1}
        width={Math.max(0, width - 2)}
        height={Math.max(0, height - 2)}
        rx={4}
        fill={fill}
      />
      {mostraRotulo && (
        <text x={x + 8} y={y + 18} fill="#ffffff" fontSize={11} fontWeight={600}>
          {String(name).slice(0, Math.floor(width / 7))}
        </text>
      )}
    </g>
  );
}

/** Treemap de despesas por conta — magnitude em escala sequencial de teal. */
export function ExpenseTreemap({ dados }: { dados: DespesaConta[] }) {
  const cores = useThemeColors();
  const escuro = document.documentElement.classList.contains("dark");
  const max = Math.max(...dados.map((d) => d.valor), 1);

  const nos: NoTreemap[] = dados.map((d) => ({
    name: d.descricaoConta,
    size: d.valor,
    pct: d.pct,
    fill: corSequencial(Math.sqrt(d.valor / max), escuro),
  }));

  return (
    <ResponsiveContainer width="100%" height="100%">
      <Treemap
        data={nos}
        dataKey="size"
        stroke="none"
        isAnimationActive={false}
        content={<Celula ink={cores.ink} />}
      >
        <Tooltip
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const d = payload[0].payload as NoTreemap;
            return (
              <ChartTooltipBox
                titulo={d.name}
                itens={[
                  { nome: "Valor", valor: d.size },
                  { nome: "% do total", valor: d.pct ?? 0, formato: "pct" },
                ]}
              />
            );
          }}
        />
      </Treemap>
    </ResponsiveContainer>
  );
}
