const brl = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  maximumFractionDigits: 2,
});

const brlCompact = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  notation: "compact",
  maximumFractionDigits: 2,
});

const pct = new Intl.NumberFormat("pt-BR", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

export const fmtBRL = (v: number | null | undefined) =>
  v == null ? "—" : brl.format(v);

export const fmtBRLCompact = (v: number | null | undefined) =>
  v == null ? "—" : brlCompact.format(v);

export const fmtPct = (v: number | null | undefined) =>
  v == null ? "—" : pct.format(v);

/** Cor semântica para resultados: positivo bom, negativo ruim. */
export const corResultado = (v: number | null | undefined) =>
  v == null || v === 0 ? "text-muted-foreground" : v > 0 ? "text-good" : "text-bad";

// ------------------------------------------------------------------------ datas
const dataHora = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "America/Sao_Paulo",
});

/** Instante exato no fuso de Brasília (a API grava UTC). */
export const fmtDataHora = (iso: string) => dataHora.format(new Date(iso));

const relativo = new Intl.RelativeTimeFormat("pt-BR", { numeric: "auto" });
const ESCALAS: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 24 * 3600],
  ["month", 30 * 24 * 3600],
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];

/** "há 2 dias", "agora mesmo" — o que o olho lê primeiro na timeline. */
export function fmtRelativo(iso: string): string {
  const segundos = (Date.now() - new Date(iso).getTime()) / 1000;
  if (segundos < 60) return "agora mesmo";
  for (const [unidade, tamanho] of ESCALAS) {
    if (segundos >= tamanho) return relativo.format(-Math.floor(segundos / tamanho), unidade);
  }
  return "agora mesmo";
}
