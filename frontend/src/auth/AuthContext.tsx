import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  apiGet,
  apiPost,
  EVENTO_SESSAO_EXPIRADA,
  getToken,
  setToken,
} from "@/core/lib/api";
import type { LoginResponse, Usuario } from "@/core/types/api";

interface AuthCtx {
  usuario: Usuario | null;
  carregando: boolean; // validando token salvo no arranque
  login: (usuario: string, senha: string) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [carregando, setCarregando] = useState(true);

  const logout = useCallback(() => {
    setToken(null);
    setUsuario(null);
  }, []);

  // valida o token salvo ao abrir o app
  useEffect(() => {
    if (getToken() == null) {
      setCarregando(false);
      return;
    }
    apiGet<Usuario>("/api/auth/me")
      .then((u) => setUsuario(u))
      .catch(() => setToken(null))
      .finally(() => setCarregando(false));
  }, []);

  // sessão expirou/invalidou no meio do uso → desloga
  useEffect(() => {
    const aoExpirar = () => logout();
    window.addEventListener(EVENTO_SESSAO_EXPIRADA, aoExpirar);
    return () => window.removeEventListener(EVENTO_SESSAO_EXPIRADA, aoExpirar);
  }, [logout]);

  const login = useCallback(async (login: string, senha: string) => {
    const { status, body } = await apiPost<LoginResponse & { detail?: string }>(
      "/api/auth/login",
      { usuario: login, senha },
    );
    if (status === 200 && body?.token) {
      setToken(body.token);
      setUsuario(body.usuario);
      return;
    }
    throw new Error(body?.detail ?? "Não foi possível entrar. Verifique as credenciais.");
  }, []);

  return (
    <Ctx.Provider value={{ usuario, carregando, login, logout }}>
      {children}
    </Ctx.Provider>
  );
}

export function useAuth(): AuthCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAuth fora do AuthProvider");
  return ctx;
}
