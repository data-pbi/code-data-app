import { Loader2 } from "lucide-react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "@/auth/AuthContext";
import { Login } from "@/auth/pages/Login";
import { Usuarios } from "@/auth/pages/Usuarios";
import { CLIENTES } from "@/clients";
import { CommentDrawer } from "@/core/components/comments/CommentDrawer";
import { ClienteEmConstrucao } from "@/core/components/clientes/ClienteEmConstrucao";
import { SeletorCliente } from "@/core/components/clientes/SeletorCliente";
import { AdminHeader } from "@/core/components/layout/AdminHeader";
import { Sidebar } from "@/core/components/layout/Sidebar";
import { ClienteAtivoProvider } from "@/core/context/ClienteAtivoContext";
import { CommentsProvider } from "@/core/context/CommentsContext";
import { FiltersProvider } from "@/core/context/FiltersContext";
import { useClienteSelecionado } from "@/core/hooks/useClienteSelecionado";
import type { ManifestoCliente } from "@/core/types/cliente";

/**
 * Shell da plataforma.
 *
 * Três papéis, três fluxos:
 * - admin: shell próprio (AdminHeader + Usuários), nunca vê dashboard nenhum.
 * - gestor: escolhe o cliente na tela de seleção (SeletorCliente), pode
 *   trocar a qualquer momento pela sidebar.
 * - cliente: cai direto no dashboard do `usuario.clienteSlug` — nunca vê o
 *   seletor, nunca troca.
 *
 * `@/clients` só é importado aqui (composition root) e em `auth/pages/`,
 * nunca em `core/` — quem precisa do cliente ativo consome
 * `useClienteAtivo()` (ClienteAtivoContext), o que elimina o ciclo de import
 * `core → clients → páginas do cliente → core` que já causou bug antes.
 */
export default function App() {
  const { usuario, carregando } = useAuth();
  const [slugGestor, setSlugGestor] = useClienteSelecionado();

  if (carregando) {
    return (
      <div className="flex h-full items-center justify-center text-muted-foreground">
        <Loader2 className="h-6 w-6 animate-spin" />
      </div>
    );
  }

  // sem sessão, o app inteiro é a tela de login
  if (!usuario) return <Login />;

  // admin: gestão de usuários, ponto — nunca monta Filters/CommentsProvider
  // nem qualquer coisa relacionada a dashboard de cliente.
  if (usuario.papel === "admin") {
    return (
      <div className="flex h-full flex-col">
        <AdminHeader />
        <main className="flex-1 overflow-y-auto p-6">
          <Usuarios />
        </main>
      </div>
    );
  }

  let manifesto: ManifestoCliente | null;
  let podeTrocar = false;
  let trocarCliente: (() => void) | undefined;

  if (usuario.papel === "gestor") {
    podeTrocar = true;
    trocarCliente = () => setSlugGestor(null);
    manifesto = slugGestor ? (CLIENTES[slugGestor] ?? null) : null;
    if (!manifesto) {
      return <SeletorCliente clientes={CLIENTES} onEscolher={setSlugGestor} />;
    }
  } else {
    // papel === "cliente" — nunca vê o seletor, vai direto pro cliente dele
    manifesto = usuario.clienteSlug ? (CLIENTES[usuario.clienteSlug] ?? null) : null;
    if (!manifesto) {
      return (
        <div className="flex h-full items-center justify-center p-6 text-center">
          <p className="text-sm text-muted-foreground">
            Sua conta não está vinculada a nenhum cliente. Contate o suporte.
          </p>
        </div>
      );
    }
  }

  return (
    <ClienteAtivoProvider value={{ clienteAtivo: manifesto, podeTrocar, trocarCliente }}>
      <div className="flex h-full">
        <Sidebar />
        <main className="flex-1 overflow-y-auto p-6">
          {manifesto.status === "em_construcao" ? (
            <ClienteEmConstrucao />
          ) : (
            <FiltersProvider>
              <CommentsProvider>
                <Routes>
                  {manifesto.rotas.map(({ caminho, Componente }) => (
                    <Route key={caminho} path={caminho} element={<Componente />} />
                  ))}
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
                <CommentDrawer />
              </CommentsProvider>
            </FiltersProvider>
          )}
        </main>
      </div>
    </ClienteAtivoProvider>
  );
}
