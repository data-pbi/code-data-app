import { createContext, useContext, type ReactNode } from "react";
import type { ManifestoCliente } from "@/core/types/cliente";

/**
 * Qual cliente está ativo na sessão atual — e se dá pra trocar.
 *
 * Existe pra quebrar de vez o ciclo de import `core → clients → páginas do
 * cliente → core`: antes, `Sidebar`/`CommentsContext` importavam
 * `clienteAtivo` direto de `@/clients`, e como `@/clients` carrega as
 * páginas do cliente (que importam componentes do `core` de volta), isso
 * causava "Cannot access 'clienteAtivo' before initialization" sempre que
 * algo lia a constante no topo do módulo.
 *
 * Só `App.tsx` (fora de `core/`) importa `@/clients` e resolve qual
 * `ManifestoCliente` está ativo; este contexto carrega o resultado pro
 * resto da árvore. `core/` nunca mais precisa importar `@/clients` —
 * verificável com `grep -r 'from "@/clients"' src/core/` voltando vazio.
 */
interface ClienteAtivoCtx {
  clienteAtivo: ManifestoCliente;
  /** true só na sessão de um gestor (ele escolheu o cliente, pode trocar). */
  podeTrocar: boolean;
  /** Definido só quando `podeTrocar` — volta pra tela de seleção. */
  trocarCliente?: () => void;
}

const Ctx = createContext<ClienteAtivoCtx | null>(null);

export function ClienteAtivoProvider({
  value,
  children,
}: {
  value: ClienteAtivoCtx;
  children: ReactNode;
}) {
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useClienteAtivo(): ClienteAtivoCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useClienteAtivo fora do ClienteAtivoProvider");
  return ctx;
}
