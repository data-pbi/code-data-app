import { MessageSquare, MessageSquarePlus } from "lucide-react";
import { useComments } from "@/core/context/CommentsContext";
import { cn } from "@/core/lib/cn";
import { fmtRelativo } from "@/core/lib/format";

/** Âncora de comentários de um visual.
 *
 * Sem comentários: some para o leitor (ele não pode alimentar a tela) e fica
 * fantasma para o gestor, aparecendo no hover do card. Com comentários: pílula
 * visível para todo mundo.
 */
export function CommentBadge({
  visualId,
  className,
}: {
  visualId: string;
  className?: string;
}) {
  const { pagina, resumoDe, abrir, podeComentar } = useComments();
  if (!pagina) return null;

  const resumo = resumoDe(visualId);
  const total = resumo?.total ?? 0;

  if (total === 0 && !podeComentar) return null;

  const titulo =
    total === 0
      ? "Comentar este visual no contexto atual"
      : `${total} ${total === 1 ? "comentário" : "comentários"}` +
        (resumo?.ultimoAutor
          ? ` · último de ${resumo.ultimoAutor}, ${fmtRelativo(resumo.ultimoEm)}`
          : "");

  return (
    <button
      type="button"
      onClick={() => abrir(visualId)}
      title={titulo}
      aria-label={titulo}
      className={cn(
        "inline-flex shrink-0 items-center gap-1 rounded px-1.5 py-0.5 text-xs font-medium",
        "transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary",
        total > 0
          ? "bg-primary/10 text-primary-dark hover:bg-primary/20"
          // sem comentários: discreto mas sempre visível para quem pode
          // comentar — escondido no hover, ninguém acha a funcionalidade
          : "text-muted-foreground opacity-50 hover:bg-muted hover:text-foreground hover:opacity-100 focus-visible:opacity-100 group-hover:opacity-100",
        className,
      )}
    >
      {total > 0 ? (
        <>
          <MessageSquare className="h-3.5 w-3.5" aria-hidden />
          {total}
        </>
      ) : (
        <MessageSquarePlus className="h-3.5 w-3.5" aria-hidden />
      )}
    </button>
  );
}
