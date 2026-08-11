import { useMemo } from "react";
import { useTheme } from "@/core/context/ThemeContext";

export interface ChartColors {
  chart: string[]; // paleta categórica em ordem fixa
  primary: string;
  primaryDark: string;
  good: string;
  bad: string;
  wfDecrease: string;
  grid: string;
  ink: string;
  inkMuted: string;
  card: string;
}

/** Resolve as CSS vars em hex reais — SVG do Recharts não aceita var() em
 * todos os atributos; recalcula quando o tema muda. */
export function useThemeColors(): ChartColors {
  const { tema } = useTheme();
  return useMemo(() => {
    const estilo = getComputedStyle(document.documentElement);
    const v = (nome: string) => estilo.getPropertyValue(nome).trim();
    return {
      chart: [1, 2, 3, 4, 5, 6].map((n) => v(`--chart-${n}`)),
      primary: v("--primary"),
      primaryDark: v("--primary-dark"),
      good: v("--good"),
      bad: v("--bad"),
      wfDecrease: v("--wf-decrease"),
      grid: v("--grid"),
      ink: v("--foreground"),
      inkMuted: v("--muted-foreground"),
      card: v("--card"),
    };
  }, [tema]);
}
