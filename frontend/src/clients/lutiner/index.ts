import {
  FileSpreadsheet,
  LayoutDashboard,
  Receipt,
  Table2,
  Users,
} from "lucide-react";
import type { ManifestoCliente } from "@/core/types/cliente";
import { VisaoExecutiva } from "./pages/VisaoExecutiva";
import { ResultadoEquipe } from "./pages/ResultadoEquipe";
import { Custos } from "./pages/Custos";
import { DreCompleta } from "./pages/DreCompleta";
import { Relatorios } from "./pages/Relatorios";

/** Manifesto do Grupo Lutiner — marca, navegação e páginas do dashboard. */
export const CLIENTE: ManifestoCliente = {
  slug: "lutiner",
  nome: "GRUPO LUTINER",
  descricao: "CODE CONSULTORIA · Resultados Gerenciais",
  logoUrl: "/clients/lutiner/assets/logo_grupo_lutiner.png",
  status: "disponivel",
  rotas: [
    {
      caminho: "/",
      rotulo: "Painel Geral",
      Icone: LayoutDashboard,
      Componente: VisaoExecutiva,
      paginaComentarios: "visao-executiva",
    },
    {
      caminho: "/equipes",
      rotulo: "Resultado por Equipe",
      Icone: Users,
      Componente: ResultadoEquipe,
      paginaComentarios: "equipes",
    },
    {
      caminho: "/custos",
      rotulo: "Custos",
      Icone: Receipt,
      Componente: Custos,
      paginaComentarios: "custos",
    },
    {
      caminho: "/dre",
      rotulo: "DRE Completa",
      Icone: Table2,
      Componente: DreCompleta,
      paginaComentarios: "dre",
    },
    // relatórios dispara a automação de ETL/PDF — não recebe comentários
    {
      caminho: "/relatorios",
      rotulo: "Relatórios",
      Icone: FileSpreadsheet,
      Componente: Relatorios,
    },
  ],
};
