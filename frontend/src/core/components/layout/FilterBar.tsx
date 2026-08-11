import { useFilters } from "@/core/context/FiltersContext";
import { Select } from "@/core/components/ui/select";
import { Tabs } from "@/core/components/ui/tabs";
import { Skeleton } from "@/core/components/ui/skeleton";

/** Filtros globais: Ano, Mês, Unidade, Equipe — uma linha acima dos gráficos. */
export function FilterBar() {
  const { filtro, setFiltro, meta } = useFilters();

  if (!meta) {
    return (
      <div className="mb-4 flex gap-3">
        {[0, 1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-14 w-36" />
        ))}
      </div>
    );
  }

  const mesesDoAno = meta.meses.filter((m) => m.ano === filtro.ano);

  return (
    <div className="mb-4 flex flex-wrap items-end gap-3">
      <Select
        label="Ano"
        value={filtro.ano ?? ""}
        onChange={(e) => {
          const ano = Number(e.target.value);
          const primeiro = meta.meses.find((m) => m.ano === ano);
          setFiltro({ ano, mes: primeiro?.mes ?? null });
        }}
      >
        {meta.anos.map((a) => (
          <option key={a} value={a}>
            {a}
          </option>
        ))}
      </Select>

      <Select
        label="Mês"
        value={filtro.mes ?? ""}
        onChange={(e) => setFiltro({ mes: Number(e.target.value) })}
      >
        {mesesDoAno.map((m) => (
          <option key={m.anoMes} value={m.mes}>
            {m.nome}
          </option>
        ))}
      </Select>

      <div className="flex flex-col gap-1 text-xs text-muted-foreground">
        Unidade
        <Tabs
          opcoes={[
            { valor: "grupo", rotulo: "Grupo" },
            ...meta.unidades.map((u) => ({ valor: String(u.id), rotulo: u.nome })),
          ]}
          valor={filtro.unidade == null ? "grupo" : String(filtro.unidade)}
          onChange={(v) => setFiltro({ unidade: v === "grupo" ? null : Number(v) })}
        />
      </div>

      <Select
        label="Equipe"
        value={filtro.equipes.length === 1 ? String(filtro.equipes[0]) : ""}
        onChange={(e) =>
          setFiltro({ equipes: e.target.value ? [Number(e.target.value)] : [] })
        }
      >
        <option value="">Todas</option>
        {meta.equipes.map((eq) => (
          <option key={eq.id} value={eq.id}>
            {eq.nome}
          </option>
        ))}
      </Select>
    </div>
  );
}
