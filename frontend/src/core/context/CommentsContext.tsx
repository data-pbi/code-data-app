import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useLocation } from "react-router-dom";
import { apiGet } from "@/core/lib/api";
import { useAuth } from "@/auth/AuthContext";
import { useClienteAtivo } from "@/core/context/ClienteAtivoContext";
import { useFilters } from "@/core/context/FiltersContext";
import type { ComentariosResumo, PaginaComentario, ResumoComentario } from "@/core/types/api";

interface CommentsCtx {
  pagina: PaginaComentario | null;
  /** Resumo do visual no contexto atual (undefined = sem comentários). */
  resumoDe: (visualId: string) => ResumoComentario | undefined;
  visualAberto: string | null;
  abrir: (visualId: string) => void;
  fechar: () => void;
  /** Rebusca o resumo ignorando o cache — chamado após criar/editar/arquivar. */
  recarregar: () => void;
  podeComentar: boolean;
}

const Ctx = createContext<CommentsCtx | null>(null);

const TTL_MS = 60_000;

export function CommentsProvider({ children }: { children: ReactNode }) {
  const { usuario } = useAuth();
  const { params } = useFilters();
  const { pathname } = useLocation();
  const { clienteAtivo } = useClienteAtivo();

  const paginaDaRota = useMemo<Record<string, PaginaComentario>>(
    () =>
      Object.fromEntries(
        clienteAtivo.rotas
          .filter((r) => r.paginaComentarios)
          .map((r) => [r.caminho, r.paginaComentarios as PaginaComentario]),
      ),
    [clienteAtivo],
  );
  const pagina = paginaDaRota[pathname] ?? null;

  const [itens, setItens] = useState<ResumoComentario[]>([]);
  const [visualAberto, setVisualAberto] = useState<string | null>(null);

  // cache "pagina|filtros" -> resumo, com TTL curto: em reunião o filtro
  // vai e volta entre os mesmos recortes o tempo todo
  const cache = useRef(new Map<string, { em: number; itens: ResumoComentario[] }>());
  const chave = `${pagina}|${JSON.stringify(params)}`;

  const buscar = useCallback(
    (forcar: boolean) => {
      if (!pagina) {
        setItens([]);
        return;
      }
      const guardado = cache.current.get(chave);
      if (!forcar && guardado && Date.now() - guardado.em < TTL_MS) {
        setItens(guardado.itens);
        return;
      }
      // sem await no caminho de render: os gráficos nunca esperam pelos badges
      apiGet<ComentariosResumo>("/api/comentarios/resumo", { pagina, ...params })
        .then((r) => {
          cache.current.set(chave, { em: Date.now(), itens: r.itens });
          setItens(r.itens);
        })
        .catch(() => setItens([]));
    },
    // params entra via `chave` (stringificado) — evita refetch a cada render
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [chave, pagina],
  );

  useEffect(() => {
    buscar(false);
  }, [buscar]);

  // trocar de página fecha o drawer: o visual aberto não existe na rota nova
  useEffect(() => setVisualAberto(null), [pathname]);

  const valor = useMemo<CommentsCtx>(
    () => ({
      pagina,
      resumoDe: (visualId) => itens.find((i) => i.visualId === visualId),
      visualAberto,
      abrir: setVisualAberto,
      fechar: () => setVisualAberto(null),
      recarregar: () => buscar(true),
      podeComentar: usuario?.podeComentar ?? false,
    }),
    [pagina, itens, visualAberto, buscar, usuario],
  );

  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>;
}

export function useComments(): CommentsCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useComments fora do CommentsProvider");
  return ctx;
}
