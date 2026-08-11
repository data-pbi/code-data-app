import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { apiGet } from "@/core/lib/api";
import type { FiltersMeta } from "@/core/types/api";

export interface FiltroGlobal {
  ano: number | null;
  mes: number | null;
  unidade: number | null; // null = Grupo (Matriz + Filial)
  equipes: number[];
}

interface FiltersCtx {
  filtro: FiltroGlobal;
  setFiltro: (f: Partial<FiltroGlobal>) => void;
  meta: FiltersMeta | null;
  /** Query params prontos para a API. */
  params: Record<string, number | number[] | null>;
}

const Ctx = createContext<FiltersCtx | null>(null);

export function FiltersProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<FiltersMeta | null>(null);
  const [filtro, setFiltroState] = useState<FiltroGlobal>({
    ano: null,
    mes: null,
    unidade: null,
    equipes: [],
  });

  // default: mês mais recente disponível + Grupo
  useEffect(() => {
    apiGet<FiltersMeta>("/api/filters")
      .then((m) => {
        setMeta(m);
        const ultimo = m.meses[m.meses.length - 1];
        if (ultimo) setFiltroState((f) => ({ ...f, ano: ultimo.ano, mes: ultimo.mes }));
      })
      .catch(() => setMeta(null));
  }, []);

  const valor = useMemo<FiltersCtx>(
    () => ({
      filtro,
      meta,
      setFiltro: (parcial) => setFiltroState((f) => ({ ...f, ...parcial })),
      params: {
        ano: filtro.ano,
        mes: filtro.mes,
        unidade: filtro.unidade,
        equipe: filtro.equipes.length ? filtro.equipes : null,
      },
    }),
    [filtro, meta],
  );

  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>;
}

export function useFilters(): FiltersCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useFilters fora do FiltersProvider");
  return ctx;
}
