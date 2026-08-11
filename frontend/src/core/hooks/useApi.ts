import { useEffect, useState } from "react";
import { apiGet, type QueryParams } from "@/core/lib/api";

interface Estado<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
}

/** Busca uma rota da API; refaz quando os params mudam (com abort). */
export function useApi<T>(rota: string, params: QueryParams = {}): Estado<T> {
  const [estado, setEstado] = useState<Estado<T>>({
    data: null,
    loading: true,
    error: null,
  });
  const chaveParams = JSON.stringify(params);

  useEffect(() => {
    const ctl = new AbortController();
    setEstado((e) => ({ ...e, loading: true, error: null }));
    apiGet<T>(rota, JSON.parse(chaveParams), ctl.signal)
      .then((data) => setEstado({ data, loading: false, error: null }))
      .catch((err) => {
        if (err.name !== "AbortError")
          setEstado({ data: null, loading: false, error: err.message });
      });
    return () => ctl.abort();
  }, [rota, chaveParams]);

  return estado;
}
