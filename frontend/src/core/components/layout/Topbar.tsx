import { Moon, Sun } from "lucide-react";
import { useTheme } from "@/core/context/ThemeContext";
import { useFilters } from "@/core/context/FiltersContext";
import { Button } from "@/core/components/ui/button";

export function Topbar({ titulo, subtitulo }: { titulo: string; subtitulo: string }) {
  const { tema, alternar } = useTheme();
  const { filtro, meta } = useFilters();

  const nomeMes = meta?.meses.find(
    (m) => m.ano === filtro.ano && m.mes === filtro.mes,
  )?.nome;
  const contexto = [
    nomeMes && filtro.ano ? `${nomeMes}/${filtro.ano}` : null,
    filtro.unidade
      ? meta?.unidades.find((u) => u.id === filtro.unidade)?.nome
      : "Grupo (Matriz + Filial)",
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <header className="flex items-start justify-between gap-4 pb-4">
      <div>
        <h1 className="text-xl font-bold text-foreground">{titulo}</h1>
        <p className="text-sm text-muted-foreground">
          {subtitulo}
          {contexto ? ` · ${contexto}` : ""}
        </p>
      </div>
      <Button
        variant="outline"
        size="sm"
        onClick={alternar}
        aria-label={tema === "light" ? "Ativar modo escuro" : "Ativar modo claro"}
      >
        {tema === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
        {tema === "light" ? "Escuro" : "Claro"}
      </Button>
    </header>
  );
}
