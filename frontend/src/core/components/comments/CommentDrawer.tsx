import { useEffect, useRef, useState } from "react";
import { ChevronDown, Lock, MessageSquare, X } from "lucide-react";
import { Button } from "@/core/components/ui/button";
import { Textarea } from "@/core/components/ui/textarea";
import { Skeleton } from "@/core/components/ui/skeleton";
import { CommentItem } from "@/core/components/comments/CommentItem";
import { useComments } from "@/core/context/CommentsContext";
import { useComentarios } from "@/core/hooks/useComentarios";

/** Painel lateral com a linha do tempo do visual selecionado.
 *
 * Drawer e não modal de propósito: numa reunião, o executivo continua vendo o
 * gráfico enquanto lê o histórico.
 */
export function CommentDrawer() {
  const { visualAberto, fechar, recarregar, podeComentar } = useComments();
  const [mostrarArquivados, setMostrarArquivados] = useState(false);
  const [rascunho, setRascunho] = useState("");
  const painel = useRef<HTMLDivElement>(null);
  const composer = useRef<HTMLTextAreaElement>(null);

  const {
    dados,
    carregando,
    erro,
    enviando,
    criar,
    editar,
    arquivar,
    reativar,
    carregarMais,
  } = useComentarios(visualAberto, mostrarArquivados);

  // Esc fecha; o foco entra no painel ao abrir
  useEffect(() => {
    if (!visualAberto) return;
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === "Escape") fechar();
    };
    window.addEventListener("keydown", aoTeclar);
    (podeComentar ? composer.current : painel.current)?.focus();
    return () => window.removeEventListener("keydown", aoTeclar);
  }, [visualAberto, fechar, podeComentar]);

  // ao fechar, limpa o rascunho e o filtro de arquivados
  useEffect(() => {
    if (!visualAberto) {
      setRascunho("");
      setMostrarArquivados(false);
    }
  }, [visualAberto]);

  if (!visualAberto) return null;

  async function enviar() {
    const texto = rascunho.trim();
    if (!texto) return;
    if (await criar(texto)) {
      setRascunho("");
      recarregar(); // atualiza a contagem do badge
    }
  }

  const arquivadosOcultos = !mostrarArquivados;

  return (
    <>
      <div
        className="fixed inset-0 z-40 bg-black/20"
        onClick={fechar}
        aria-hidden
      />
      <aside
        ref={painel}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-label={`Comentários · ${dados?.titulo ?? ""}`}
        className="fixed inset-y-0 right-0 z-50 flex w-full max-w-[26rem] flex-col border-l border-border bg-card shadow-lg focus:outline-none"
      >
        <header className="flex items-start justify-between gap-2 border-b border-border px-4 py-3">
          <div className="min-w-0">
            <h2 className="truncate text-sm font-semibold text-foreground">
              {dados?.titulo ?? "Comentários"}
            </h2>
            <p className="truncate text-xs text-muted-foreground" title={dados?.contextoRotulo}>
              {dados?.contextoRotulo ?? "—"}
            </p>
          </div>
          <Button variant="ghost" size="sm" onClick={fechar} aria-label="Fechar comentários">
            <X className="h-4 w-4" aria-hidden />
          </Button>
        </header>

        <div className="flex-1 overflow-y-auto px-4">
          {carregando && !dados ? (
            <div className="space-y-3 py-4">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : erro ? (
            <p className="py-6 text-center text-sm text-bad">{erro}</p>
          ) : !dados?.itens.length ? (
            <div className="flex flex-col items-center gap-2 py-10 text-center">
              <MessageSquare className="h-6 w-6 text-muted-foreground" aria-hidden />
              <p className="text-sm text-muted-foreground">
                Nenhum comentário neste recorte ainda.
              </p>
            </div>
          ) : (
            <ul className="divide-y divide-border">
              {dados.itens.map((c) => (
                <CommentItem
                  key={c.id}
                  comentario={c}
                  enviando={enviando}
                  onEditar={editar}
                  onArquivar={async (id) => {
                    const ok = await arquivar(id);
                    if (ok) recarregar();
                    return ok;
                  }}
                  onReativar={async (id) => {
                    const ok = await reativar(id);
                    if (ok) recarregar();
                    return ok;
                  }}
                />
              ))}
            </ul>
          )}

          {dados?.proximoCursor && (
            <Button
              variant="ghost"
              size="sm"
              className="my-2 w-full"
              onClick={carregarMais}
              disabled={carregando}
            >
              Carregar mais
            </Button>
          )}

          {arquivadosOcultos && (
            <button
              type="button"
              onClick={() => setMostrarArquivados(true)}
              className="my-2 flex w-full items-center justify-center gap-1 text-xs text-muted-foreground hover:text-foreground"
            >
              <ChevronDown className="h-3.5 w-3.5" aria-hidden />
              Mostrar arquivados
            </button>
          )}
        </div>

        <footer className="border-t border-border px-4 py-3">
          {podeComentar ? (
            <div className="space-y-2">
              <Textarea
                ref={composer}
                value={rascunho}
                onChange={(e) => setRascunho(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) enviar();
                }}
                rows={3}
                maxLength={4000}
                placeholder="Escreva um comentário sobre este recorte…"
                aria-label="Novo comentário"
              />
              <div className="flex items-center justify-between">
                <span className="text-[11px] text-muted-foreground">
                  Ctrl+Enter para enviar
                </span>
                <Button size="sm" onClick={enviar} disabled={enviando || !rascunho.trim()}>
                  Comentar
                </Button>
              </div>
              {erro && <p className="text-xs text-bad">{erro}</p>}
            </div>
          ) : (
            <p className="flex items-center gap-2 text-xs text-muted-foreground">
              <Lock className="h-3.5 w-3.5" aria-hidden />
              Somente gestores podem comentar.
            </p>
          )}
        </footer>
      </aside>
    </>
  );
}
