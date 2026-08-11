import { BadgeDollarSign, Percent, PiggyBank, Target } from "lucide-react";
import { Topbar } from "@/core/components/layout/Topbar";
import { FilterBar } from "@/core/components/layout/FilterBar";
import { KpiCard } from "@/core/components/kpi/KpiCard";
import { ChartCard } from "@/core/components/charts/ChartCard";
import { WaterfallChart } from "@/clients/lutiner/components/charts/WaterfallChart";
import { TeamResultBar } from "@/clients/lutiner/components/charts/TeamResultBar";
import { SalesTrendLine } from "@/clients/lutiner/components/charts/SalesTrendLine";
import { UnitColumns } from "@/clients/lutiner/components/charts/UnitColumns";
import { useApi } from "@/core/hooks/useApi";
import { useFilters } from "@/core/context/FiltersContext";
import { fmtBRL, fmtPct } from "@/core/lib/format";
import type {
  EquipeResultado,
  Kpis,
  PassoWaterfall,
  UnidadeVendasMargem,
  VendaMensal,
} from "@/core/types/api";

function delta(atual: number, anterior: number | undefined | null): number | null {
  if (anterior == null || anterior === 0) return null;
  return (atual - anterior) / Math.abs(anterior);
}

export function VisaoExecutiva() {
  const { params, filtro, meta } = useFilters();
  const kpis = useApi<Kpis>("/api/kpis", params);
  const wf = useApi<{ passos: PassoWaterfall[] }>("/api/dre/waterfall", params);
  const equipes = useApi<EquipeResultado[]>("/api/equipes/resultado", params);
  const serie = useApi<VendaMensal[]>("/api/series/vendas-mensal", params);
  const unidades = useApi<UnidadeVendasMargem[]>("/api/unidades/vendas-margem", params);

  const k = kpis.data;
  const ant = k?.mesAnterior;
  const rotuloEscopo = filtro.unidade
    ? meta?.unidades.find((u) => u.id === filtro.unidade)?.nome ?? ""
    : "Grupo";

  return (
    <div>
      <Topbar
        titulo="Painel Geral"
        subtitulo="Resultados gerenciais consolidados · valores realizados"
      />
      <FilterBar />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          rotulo={`Vendas (${rotuloEscopo})`}
          visualId="kpi-vendas"
          valor={k ? fmtBRL(k.vendas) : null}
          delta={k && ant ? delta(k.vendas, ant.vendas) : null}
          Icone={BadgeDollarSign}
          accent="bg-primary"
          loading={kpis.loading}
        />
        <KpiCard
          rotulo="Margem"
          visualId="kpi-margem"
          valor={k ? fmtBRL(k.margem) : null}
          delta={k && ant ? delta(k.margem, ant.margem) : null}
          Icone={PiggyBank}
          accent="bg-primary-dark"
          loading={kpis.loading}
        />
        <KpiCard
          rotulo="% Margem"
          visualId="kpi-margem-pct"
          valor={k ? fmtPct(k.margemPct) : null}
          Icone={Percent}
          accent="bg-gold"
          loading={kpis.loading}
        />
        <KpiCard
          rotulo="Resultado antes IR/CSLL"
          visualId="kpi-resultado-ir"
          valor={k ? fmtBRL(k.resultadoAntesIR) : null}
          delta={k && ant ? delta(k.resultadoAntesIR, ant.resultadoAntesIR) : null}
          Icone={Target}
          accent="bg-good"
          loading={kpis.loading}
        />
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-5">
        <div className="xl:col-span-3">
          <ChartCard
            titulo="Cascata do resultado (DRE)"
            visualId="grafico-waterfall-dre"
            subtitulo="De Vendas ao Resultado antes de IR e CSLL"
            loading={wf.loading}
            error={wf.error}
            vazio={!wf.data?.passos.length}
            altura={300}
          >
            {wf.data && <WaterfallChart passos={wf.data.passos} />}
          </ChartCard>
        </div>
        <div className="xl:col-span-2">
          <ChartCard
            titulo="Resultado por equipe"
            visualId="grafico-resultado-equipe"
            subtitulo="Resultado direto das equipes (linha 11)"
            loading={equipes.loading}
            error={equipes.error}
            vazio={!equipes.data?.length}
            altura={300}
          >
            {equipes.data && <TeamResultBar dados={equipes.data} />}
          </ChartCard>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard
          titulo="Evolução de vendas e margem"
          visualId="grafico-serie-vendas"
          subtitulo="Série mensal realizada"
          loading={serie.loading}
          error={serie.error}
          vazio={!serie.data?.length}
          altura={240}
        >
          {serie.data && <SalesTrendLine dados={serie.data} />}
        </ChartCard>
        <ChartCard
          titulo="Vendas e margem por unidade"
          visualId="grafico-unidades"
          subtitulo="Matriz × Filial no período filtrado"
          loading={unidades.loading}
          error={unidades.error}
          vazio={!unidades.data?.length}
          altura={240}
        >
          {unidades.data && <UnitColumns dados={unidades.data} />}
        </ChartCard>
      </div>
    </div>
  );
}
