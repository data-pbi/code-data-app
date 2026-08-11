import { useState } from "react";
import { Archive, ArchiveRestore, Pencil } from "lucide-react";
import { Button } from "@/core/components/ui/button";
import { Textarea } from "@/core/components/ui/textarea";
import { cn } from "@/core/lib/cn";
import { fmtDataHora, fmtRelativo } from "@/core/lib/format";
import type { Comentario, Papel } from "@/core/types/api";

const ROTULO_PAPEL: Record<Papel, string> = {
  admin: "Administrador",
  gestor: "Gestor",
  cliente: "Cliente",
};

/** Cor do avatar derivada do id — estável entre sessões, sem guardar nada.
 *  Só tokens do tema (tailwind.config.ts), para funcionar em claro e escuro. */
const CORES = ["bg-primary", "bg-primary-dark", "bg-gold", "bg-good"];

function Avatar({ autor }: { autor: Comentario["autor"] }) {
  if (autor.avatarUrl) {
    return (
      <img
        src={autor.avatarUrl}
        alt=""
        className="h-8 w-8 shrink-0 rounded-full object-cover"
      />
    );
  }
  return (
    <div
      className={cn(
        "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
        "text-[11px] font-semibold text-white",
        CORES[autor.id % CORES.length],
      )}
      aria-hidden
    >
      {autor.iniciais}
    </div>
  );
}

interface Props {
  comentario: Comentario;
  enviando: boolean;
  onEditar: (id: number, texto: string, versao: number) => Promise<boolean>;
  onArquivar: (id: number) => Promise<boolean>;
  onReativar: (id: number) => Promise<boolean>;
}

export function CommentItem({
  comentario: c,
  enviando,
  onEditar,
  onArquivar,
  onReativar,
}: Props) {
  const [editando, setEditando] = useState(false);
  const [rascunho, setRascunho] = useState(c.texto);
  const arquivado = c.status === "arquivado";

  async function salvar() {
    if (await onEditar(c.id, rascunho.trim(), c.versao)) setEditando(false);
  }

  return (
    <li
      className={cn(
        "group/item relative border-l-2 py-3 pl-4",
        arquivado ? "border-border opacity-60" : "border-primary/40",
      )}
    >
      <div className="flex items-start gap-2.5">
        <Avatar autor={c.autor} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-baseline gap-x-2">
            <span className="text-sm font-semibold text-foreground">{c.autor.nome}</span>
            <span className="text-[11px] text-muted-foreground">
              {c.autor.cargo ?? ROTULO_PAPEL[c.autor.papel]}
            </span>
          </div>
          <div className="text-[11px] text-muted-foreground" title={fmtDataHora(c.criadoEm)}>
            {fmtRelativo(c.criadoEm)} · {fmtDataHora(c.criadoEm)}
            {c.editadoEm && <span className="ml-1 italic">(editado)</span>}
            {arquivado && <span className="ml-1 italic">· arquivado</span>}
          </div>

          {editando ? (
            <div className="mt-2 space-y-2">
              <Textarea
                value={rascunho}
                onChange={(e) => setRascunho(e.target.value)}
                rows={3}
                autoFocus
              />
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={salvar}
                  disabled={enviando || !rascunho.trim() || rascunho.trim() === c.texto}
                >
                  Salvar
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setRascunho(c.texto);
                    setEditando(false);
                  }}
                >
                  Cancelar
                </Button>
              </div>
            </div>
          ) : (
            <p className="mt-1.5 whitespace-pre-wrap text-sm text-foreground/90">{c.texto}</p>
          )}
        </div>
      </div>

      {c.podeEditar && !editando && (
        <div className="mt-1.5 flex justify-end gap-1 opacity-0 transition-opacity focus-within:opacity-100 group-hover/item:opacity-100">
          {!arquivado && (
            <>
              <Button size="sm" variant="ghost" onClick={() => setEditando(true)}>
                <Pencil className="h-3.5 w-3.5" aria-hidden />
                Editar
              </Button>
              <Button
                size="sm"
                variant="ghost"
                disabled={enviando}
                onClick={() => onArquivar(c.id)}
              >
                <Archive className="h-3.5 w-3.5" aria-hidden />
                Arquivar
              </Button>
            </>
          )}
          {arquivado && (
            <Button
              size="sm"
              variant="ghost"
              disabled={enviando}
              onClick={() => onReativar(c.id)}
            >
              <ArchiveRestore className="h-3.5 w-3.5" aria-hidden />
              Reativar
            </Button>
          )}
        </div>
      )}
    </li>
  );
}
