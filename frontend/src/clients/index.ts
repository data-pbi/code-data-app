import type { ManifestoCliente } from "@/core/types/cliente";
import { CLIENTE as lutiner } from "./lutiner";
import { CLIENTE as diricartti } from "./diricartti";
import { CLIENTE as gefpel } from "./gefpel";

/**
 * Registro de todos os clientes conhecidos pelo bundle — reais e "em
 * construção". Quem decide qual fica ativo numa sessão é `App.tsx` (gestor
 * escolhe na tela de seleção; cliente é resolvido por `usuario.clienteSlug`),
 * nunca este arquivo.
 *
 * Cadastrar um cliente placeholder (sem dashboard ainda) = criar
 * `src/clients/<slug>/index.ts` com um manifesto mínimo (`rotas: []`,
 * `status: "em_construcao"`) e acrescentar uma linha aqui. Nenhuma mudança
 * de backend é necessária — sem pacote em `app/clients/<slug>/`, o cliente
 * nunca aparece no registry e não monta rota nenhuma.
 */
export const CLIENTES: Record<string, ManifestoCliente> = {
  [lutiner.slug]: lutiner,
  [diricartti.slug]: diricartti,
  [gefpel.slug]: gefpel,
};
