import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost, apiPut, buildQuery } from "@/core/lib/api";
import { useFilters } from "@/core/context/FiltersContext";
import type { Comentario, ComentariosTimeline } from "@/core/types/api";

interface Estado {
  dados: ComentariosTimeline | null;
  carregando: boolean;
  erro: string | null;
  enviando: boolean;
}

const INICIAL: Estado = { dados: null, carregando: false, erro: null, enviando: false };

/** Timeline de um visual no contexto atual — buscada só quando o drawer abre.
 *
 * O contexto vai sempre nos query params (inclusive no POST): quem deriva o
 * hash é o servidor.
 */
export function useComentarios(visualId: string | null, incluirArquivados: boolean) {
  const { params } = useFilters();
  const [estado, setEstado] = useState<Estado>(INICIAL);
  const chaveParams = JSON.stringify(params);

  const buscar = useCallback(
    async (cursor?: string) => {
      if (!visualId) return;
      setEstado((e) => ({ ...e, carregando: true, erro: null }));
      try {
        const r = await apiGet<ComentariosTimeline>("/api/comentarios", {
          visualId,
          incluirArquivados: String(incluirArquivados),
          ...JSON.parse(chaveParams),
          ...(cursor ? { cursor } : {}),
        });
        setEstado((e) => ({
          ...e,
          carregando: false,
          // "carregar mais" acumula; uma busca nova substitui
          dados:
            cursor && e.dados ? { ...r, itens: [...e.dados.itens, ...r.itens] } : r,
        }));
      } catch (err) {
        setEstado((e) => ({
          ...e,
          carregando: false,
          erro: err instanceof Error ? err.message : "Falha ao carregar comentários.",
        }));
      }
    },
    [visualId, chaveParams, incluirArquivados],
  );

  useEffect(() => {
    if (visualId) buscar();
    else setEstado(INICIAL);
  }, [visualId, buscar]);

  /** Envolve as mutações: marca `enviando`, recarrega e expõe o erro da API. */
  const mutar = useCallback(
    async (acao: () => Promise<{ status: number; body: unknown }>) => {
      setEstado((e) => ({ ...e, enviando: true, erro: null }));
      const { status, body } = await acao();
      if (status < 200 || status >= 300) {
        const detalhe = (body as { detail?: string } | null)?.detail;
        setEstado((e) => ({
          ...e,
          enviando: false,
          erro: detalhe ?? `Falha na operação (erro ${status}).`,
        }));
        return false;
      }
      await buscar();
      setEstado((e) => ({ ...e, enviando: false }));
      return true;
    },
    [buscar],
  );

  const criar = useCallback(
    (texto: string) =>
      mutar(() =>
        apiPost<Comentario>(`/api/comentarios${buildQuery(JSON.parse(chaveParams))}`, {
          visualId,
          texto,
        }),
      ),
    [mutar, visualId, chaveParams],
  );

  const editar = useCallback(
    (id: number, texto: string, versao: number) =>
      mutar(() => apiPut<Comentario>(`/api/comentarios/${id}`, { texto, versao })),
    [mutar],
  );

  const arquivar = useCallback(
    (id: number) => mutar(() => apiPost<Comentario>(`/api/comentarios/${id}/arquivar`)),
    [mutar],
  );

  const reativar = useCallback(
    (id: number) => mutar(() => apiPost<Comentario>(`/api/comentarios/${id}/reativar`)),
    [mutar],
  );

  const carregarMais = useCallback(() => {
    if (estado.dados?.proximoCursor) buscar(estado.dados.proximoCursor);
  }, [estado.dados, buscar]);

  return { ...estado, criar, editar, arquivar, reativar, carregarMais };
}
