import type { ComponentType } from "react";
import type { LucideIcon } from "lucide-react";
import type { PaginaComentario } from "./api";

/** Uma rota do dashboard de um cliente: navegação, página e âncora de comentários. */
export interface RotaCliente {
  caminho: string;
  rotulo: string;
  Icone: LucideIcon;
  Componente: ComponentType;
  /**
   * Página correspondente no registro do backend
   * (`app/core/comments/contexto.py::VISUAIS`). Omitir = rota sem comentários.
   */
  paginaComentarios?: PaginaComentario;
}

/**
 * Manifesto de um cliente. É o único contrato entre o shell da plataforma
 * (login, sidebar, roteador) e o dashboard de um cliente: para adicionar um
 * cliente novo basta criar `src/clients/<slug>/index.ts` exportando isto.
 *
 * Um cliente "em_construcao" (sem dashboard real ainda) é um manifesto
 * válido com `rotas: []` — não precisa de nenhum código no backend, já que
 * `app/clients/registry.py` só descobre clientes que tenham pacote Python.
 */
export interface ManifestoCliente {
  slug: string;
  nome: string;
  descricao: string;
  /** Convenção fixa: `/clients/<slug>/logo.png`, servido de `public/`. */
  logoUrl: string;
  status: "disponivel" | "em_construcao";
  rotas: RotaCliente[];
}
