import { NavLink } from "react-router-dom";
import { ArrowLeftRight, ShieldCheck, LogOut } from "lucide-react";
import { cn } from "@/core/lib/cn";
import { useAuth } from "@/auth/AuthContext";
import { useClienteAtivo } from "@/core/context/ClienteAtivoContext";
import type { Papel } from "@/core/types/api";

const ROTULO_PAPEL: Record<Papel, string> = {
  admin: "Administrador",
  gestor: "Gestor",
  cliente: "Cliente",
};

export function Sidebar() {
  const { usuario, logout } = useAuth();
  const { clienteAtivo, podeTrocar, trocarCliente } = useClienteAtivo();
  const itens = clienteAtivo.rotas.map(({ caminho, rotulo, Icone }) => ({
    para: caminho,
    rotulo,
    Icone,
  }));
  const links = usuario?.podeGerenciarUsuarios
    ? [...itens, { para: "/usuarios", rotulo: "Usuários", Icone: ShieldCheck }]
    : itens;

  return (
    <aside className="flex w-56 shrink-0 flex-col border-r border-border bg-card">
      <div className="border-b border-border px-4 py-4">
        <div className="text-base font-bold tracking-tight text-primary-dark">
          {clienteAtivo.nome}
        </div>
        <div className="text-[11px] text-muted-foreground">
          {clienteAtivo.descricao}
        </div>
      </div>

      <nav className="flex flex-1 flex-col gap-0.5 p-2">
        {links.map(({ para, rotulo, Icone }) => (
          <NavLink
            key={para}
            to={para}
            end={para === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-2.5 rounded px-3 py-2 text-sm transition-colors",
                isActive
                  ? "bg-primary/10 font-semibold text-primary-dark"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )
            }
          >
            <Icone className="h-4 w-4" aria-hidden />
            {rotulo}
          </NavLink>
        ))}
      </nav>

      {usuario && (
        <div className="border-t border-border p-3">
          <div className="mb-2 min-w-0">
            <div className="truncate text-sm font-medium text-foreground" title={usuario.nome}>
              {usuario.nome}
            </div>
            <div className="flex items-center gap-1.5">
              <span className="inline-block h-1.5 w-1.5 rounded-full bg-primary" aria-hidden />
              <span className="text-[11px] text-muted-foreground">
                {ROTULO_PAPEL[usuario.papel]}
              </span>
            </div>
          </div>
          {podeTrocar && trocarCliente && (
            <button
              onClick={trocarCliente}
              className={cn(
                "flex w-full items-center gap-2 rounded px-3 py-2 text-sm transition-colors",
                "text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
            >
              <ArrowLeftRight className="h-4 w-4" aria-hidden />
              Trocar cliente
            </button>
          )}
          <button
            onClick={logout}
            className={cn(
              "flex w-full items-center gap-2 rounded px-3 py-2 text-sm transition-colors",
              "text-muted-foreground hover:bg-muted hover:text-foreground",
            )}
          >
            <LogOut className="h-4 w-4" aria-hidden />
            Sair
          </button>
        </div>
      )}
    </aside>
  );
}
