import { useState } from "react";
import { Hammer } from "lucide-react";
import { useClienteAtivo } from "@/core/context/ClienteAtivoContext";
import { Button } from "@/core/components/ui/button";

/**
 * Tela de aviso para um cliente sem dashboard real ainda.
 *
 * Sem props: quando renderizado, já está dentro do `ClienteAtivoProvider`
 * (ver App.tsx), então lê o manifesto direto do contexto. De propósito, esta
 * tela nunca é envolvida por `FiltersProvider`/`CommentsProvider` — evita
 * qualquer chamada a `/api/...` sem prefixo de cliente, que hoje sempre
 * resolveria pro cliente ativo do backend (`CLIENTE_ATIVO`), não pro cliente
 * "em desenvolvimento" sendo visualizado.
 */
export function ClienteEmConstrucao() {
  const { clienteAtivo, podeTrocar, trocarCliente } = useClienteAtivo();
  const [logoQuebrada, setLogoQuebrada] = useState(false);

  return (
    <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
      {logoQuebrada ? (
        <Hammer className="h-10 w-10 text-muted-foreground" aria-hidden />
      ) : (
        <img
          src={clienteAtivo.logoUrl}
          alt=""
          className="max-h-16 max-w-16 object-contain"
          onError={() => setLogoQuebrada(true)}
        />
      )}
      <div>
        <h1 className="text-base font-semibold text-foreground">{clienteAtivo.nome}</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Este dashboard está em desenvolvimento. Volte em breve.
        </p>
      </div>
      {podeTrocar && trocarCliente && (
        <Button variant="outline" size="sm" onClick={trocarCliente}>
          Escolher outro cliente
        </Button>
      )}
    </div>
  );
}
