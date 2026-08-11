import { useState, type FormEvent } from "react";
import { Loader2, LogIn } from "lucide-react";
import { useAuth } from "@/auth/AuthContext";
import { useTheme } from "@/core/context/ThemeContext";
import { Button } from "@/core/components/ui/button";
import { Input } from "@/core/components/ui/input";

export function Login() {
  const { login } = useAuth();
  const { tema } = useTheme();
  const [usuario, setUsuario] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function entrar(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      await login(usuario.trim(), senha);
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Falha ao entrar.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="flex min-h-full items-center justify-center bg-muted/40 p-6" data-tema={tema}>
      <div className="w-full max-w-sm">
        <div className="mb-6 text-center">
          <div className="text-xl font-bold tracking-tight text-primary-dark">
            CODE DATA APP
          </div>
          <div className="text-xs text-muted-foreground">
            CODE CONSULTORIA · Plataforma de Resultados Gerenciais
          </div>
        </div>

        <form
          onSubmit={entrar}
          className="flex flex-col gap-4 rounded-lg border border-border bg-card p-6 shadow-sm"
        >
          <div>
            <h1 className="text-base font-semibold text-foreground">Entrar</h1>
            <p className="text-xs text-muted-foreground">
              Acesse com seu usuário e senha.
            </p>
          </div>

          <Input
            id="usuario"
            label="Usuário"
            value={usuario}
            onChange={(e) => setUsuario(e.target.value)}
            autoComplete="username"
            autoFocus
            required
          />
          <Input
            id="senha"
            label="Senha"
            type="password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            autoComplete="current-password"
            required
          />

          {erro && (
            <p className="rounded border border-bad/30 bg-bad/10 px-3 py-2 text-xs text-bad">
              {erro}
            </p>
          )}

          <Button type="submit" disabled={enviando} className="w-full">
            {enviando ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <LogIn className="h-4 w-4" />
            )}
            {enviando ? "Entrando…" : "Entrar"}
          </Button>
        </form>
      </div>
    </div>
  );
}
