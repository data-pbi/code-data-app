import { useState } from "react";
import { Building2 } from "lucide-react";
import type { ManifestoCliente } from "@/core/types/cliente";
import { cn } from "@/core/lib/cn";

interface SeletorClienteProps {
  clientes: Record<string, ManifestoCliente>;
  onEscolher: (slug: string) => void;
}

/**
 * Tela de seleção de dashboard — só o gestor vê. Recebe `clientes` por prop
 * (em vez de importar `@/clients` direto) mesmo vivendo em `core/`: mantém a
 * regra "core nunca importa @/clients" válida sem abrir exceção, já que quem
 * pode importar o registro de clientes é só `App.tsx` (composition root).
 */
export function SeletorCliente({ clientes, onEscolher }: SeletorClienteProps) {
  const lista = Object.values(clientes).sort((a, b) => a.nome.localeCompare(b.nome));

  return (
    <div className="flex min-h-full items-center justify-center bg-muted/40 p-6">
      <div className="w-full max-w-3xl">
        <div className="mb-6 text-center">
          <h1 className="text-lg font-semibold text-foreground">Selecione o cliente</h1>
          <p className="text-sm text-muted-foreground">
            Escolha qual dashboard você quer visualizar.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          {lista.map((c) => (
            <CartaoCliente key={c.slug} cliente={c} onClick={() => onEscolher(c.slug)} />
          ))}
        </div>
      </div>
    </div>
  );
}

function CartaoCliente({
  cliente,
  onClick,
}: {
  cliente: ManifestoCliente;
  onClick: () => void;
}) {
  const [logoQuebrada, setLogoQuebrada] = useState(false);
  const emConstrucao = cliente.status !== "disponivel";

  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex flex-col items-center gap-3 rounded-lg border border-border bg-card p-6",
        "shadow-sm transition-colors hover:border-primary hover:bg-primary/5",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary",
      )}
    >
      <div className="relative flex h-16 w-16 items-center justify-center">
        {logoQuebrada ? (
          <Building2 className="h-8 w-8 text-muted-foreground" aria-hidden />
        ) : (
          <img
            src={cliente.logoUrl}
            alt=""
            className="max-h-16 max-w-16 object-contain"
            onError={() => setLogoQuebrada(true)}
          />
        )}
      </div>

      <span className="text-center text-sm font-medium text-foreground">{cliente.nome}</span>

      {emConstrucao && (
        <span className="rounded bg-muted px-2 py-0.5 text-[11px] text-muted-foreground">
          Em desenvolvimento
        </span>
      )}
    </button>
  );
}
