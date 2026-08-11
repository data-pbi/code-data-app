import type { ManifestoCliente } from "@/core/types/cliente";

/**
 * Manifesto placeholder — sem dashboard ainda. Sem pacote correspondente em
 * `backend/app/clients/gefpel/`, então não monta rota nenhuma no backend.
 */
export const CLIENTE: ManifestoCliente = {
  slug: "gefpel",
  nome: "Gefpel",
  descricao: "Em desenvolvimento",
  logoUrl: "/clients/gefpel/assets/logo_gefpel.png",
  status: "em_construcao",
  rotas: [],
};
