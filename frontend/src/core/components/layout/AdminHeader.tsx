import { Moon, Sun, LogOut } from "lucide-react";
import { useAuth } from "@/auth/AuthContext";
import { useTheme } from "@/core/context/ThemeContext";
import { Button } from "@/core/components/ui/button";

/**
 * Cabeçalho do shell do admin — não da dashboard.
 *
 * Deliberadamente não usa `Topbar` (que chama `useFilters()`): o admin nunca
 * tem `FiltersProvider` montado, já que sua tela inteira é gestão de
 * usuários, sem nenhum dashboard/filtro de cliente por trás.
 */
export function AdminHeader() {
  const { usuario, logout } = useAuth();
  const { tema, alternar } = useTheme();

  return (
    <header className="flex items-center justify-between gap-4 border-b border-border bg-card px-6 py-3">
      <div>
        <div className="text-sm font-bold tracking-tight text-primary-dark">
          CODE DATA APP
        </div>
        <div className="text-[11px] text-muted-foreground">Administração</div>
      </div>
      <div className="flex items-center gap-3">
        <span className="text-sm text-muted-foreground">{usuario?.nome}</span>
        <Button
          variant="outline"
          size="sm"
          onClick={alternar}
          aria-label={tema === "light" ? "Ativar modo escuro" : "Ativar modo claro"}
        >
          {tema === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
        </Button>
        <Button variant="outline" size="sm" onClick={logout}>
          <LogOut className="h-4 w-4" aria-hidden />
          Sair
        </Button>
      </div>
    </header>
  );
}
