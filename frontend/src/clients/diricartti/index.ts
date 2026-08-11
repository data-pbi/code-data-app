import type { ManifestoCliente } from "@/core/types/cliente";

/**
 * Manifesto placeholder — sem dashboard ainda. Sem pacote correspondente em
 * `backend/app/clients/diricartti/`, então não monta rota nenhuma no backend.
 */
export const CLIENTE: ManifestoCliente = {
  slug: "diricartti",
  nome: "Di Ricartti",
  descricao: "Em desenvolvimento",
  logoUrl: "/clients/diricartti/assets/logo_diricartti.png",
  status: "em_construcao",
  rotas: [],
};
