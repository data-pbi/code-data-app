export type Papel = "admin" | "gestor" | "cliente";

export interface Usuario {
  id: number;
  usuario: string;
  nome: string;
  papel: Papel;
  ativo: boolean;
  criadoEm: string;
  podeGerenciarUsuarios: boolean;
  podeComentar: boolean;
  /** Só preenchido para papel "cliente" — o único dashboard que ele acessa. */
  clienteSlug: string | null;
}

export interface LoginResponse {
  token: string;
  tipo: string;
  expiraEm: number;
  usuario: Usuario;
}

// ------------------------------------------------------- comentarios contextuais
export type PaginaComentario = "visao-executiva" | "equipes" | "dre" | "custos";

export interface ComentarioAutor {
  id: number;
  nome: string;
  papel: Papel;
  cargo: string | null;
  avatarUrl: string | null;
  iniciais: string;
}

export interface Comentario {
  id: number;
  visualId: string;
  pagina: PaginaComentario;
  contextoHash: string;
  contexto: Record<string, number | number[]>;
  /** Contexto em português, montado no servidor: "Abril/2026 · Matriz · ...". */
  contextoRotulo: string;
  texto: string;
  status: "ativo" | "arquivado";
  threadPaiId: number | null;
  autor: ComentarioAutor;
  criadoEm: string;
  editadoEm: string | null;
  versao: number;
  /** Regra de posse resolvida no servidor — o front não a reimplementa. */
  podeEditar: boolean;
}

export interface ResumoComentario {
  visualId: string;
  contextoHash: string;
  total: number;
  ultimoEm: string;
  ultimoAutor: string | null;
}

export interface ComentariosResumo {
  pagina: PaginaComentario;
  itens: ResumoComentario[];
  contextoHash: Record<string, string>;
}

export interface ComentariosTimeline {
  visualId: string;
  titulo: string;
  contextoHash: string;
  contexto: Record<string, number | number[]>;
  contextoRotulo: string;
  itens: Comentario[];
  proximoCursor: string | null;
  total: number;
  podeComentar: boolean;
}

export interface FiltersMeta {
  anos: number[];
  meses: { ano: number; mes: number; nome: string; anoMes: string }[];
  unidades: { id: number; nome: string }[];
  equipes: { id: number; nome: string; canal: string }[];
}

export interface Kpis {
  vendas: number;
  margem: number;
  margemPct: number | null;
  resultadoAntesIR: number;
  mesAnterior: Omit<Kpis, "mesAnterior"> | null;
}

export interface LinhaDre {
  num: number;
  id: string;
  nome: string;
  tipo: "valor" | "subtotal";
  valores: { matriz: number; filial: number; grupo: number };
  porEquipe: Record<string, number>;
  pctVendasGrupo: number | null;
}

export interface DreCompleta {
  linhas: LinhaDre[];
}

export interface PassoWaterfall {
  nome: string;
  valor: number;
  tipo: "inicial" | "delta" | "total";
}

export interface VendaMensal {
  anoMes: string;
  ano: number;
  mes: number;
  nomeMes: string;
  vendas: number;
  margem: number;
  margemPct: number | null;
}

export interface EquipeResultado {
  idEquipe: number;
  nome: string;
  canal: string;
  vendas: number;
  margem: number;
  margemPct: number | null;
  resultadoDireto: number;
  resultadoAntesIR: number;
}

export interface EquipeCustos {
  idEquipe: number;
  nome: string;
  remuneracaoGestao: number;
  despesasDiretas: number;
  despesasReembolsaveis: number;
  logisticaInterna: number;
  logisticaExterna: number;
  rateioComercial: number;
}

export interface UnidadeVendasMargem {
  idUnidade: number;
  nome: string;
  vendas: number;
  margem: number;
  margemPct: number | null;
  resultadoAntesIR: number;
}

export interface DepartamentoMargem {
  idDepartamento: number;
  nome: string;
  vendas: number;
  margem: number;
  margemPct: number | null;
  verba: number;
}

export interface DespesaConta {
  idConta: string;
  descricaoConta: string;
  valor: number;
  pct: number | null;
}

export interface DespesaCentroCusto {
  idCentroCusto: number;
  nome: string;
  valor: number;
  pct: number | null;
}

export interface JobStatus {
  estado: "idle" | "running" | "done" | "error";
  etapa: "etl" | "gerador" | "pdf" | null;
  progresso: number;
  logs: string[];
  inicio: string | null;
  fim: string | null;
  arquivos: { excel: string | null; pdf: string | null };
  erro: string | null;
  jobId: string | null;
}
