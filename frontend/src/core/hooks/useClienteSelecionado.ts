import { useCallback, useState } from "react";

const CHAVE = "cda.clienteSelecionado";

/**
 * Slug do cliente escolhido pelo gestor na tela de seleção.
 *
 * Persistido em `sessionStorage` (não `localStorage`): sobrevive a um F5
 * durante uma reunião, mas não vaza pra outra aba/sessão do navegador nem
 * fica pendurado indefinidamente numa máquina compartilhada.
 */
export function useClienteSelecionado(): [string | null, (slug: string | null) => void] {
  const [slug, setSlugState] = useState<string | null>(() =>
    sessionStorage.getItem(CHAVE),
  );

  const setSlug = useCallback((s: string | null) => {
    if (s) sessionStorage.setItem(CHAVE, s);
    else sessionStorage.removeItem(CHAVE);
    setSlugState(s);
  }, []);

  return [slug, setSlug];
}
