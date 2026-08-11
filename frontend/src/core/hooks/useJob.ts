import { useCallback, useEffect, useRef, useState } from "react";
import { apiGet, apiPost } from "@/core/lib/api";
import type { JobStatus } from "@/core/types/api";

/** Dispara a geração do relatório e faz polling do status a cada 2s. */
export function useJob() {
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [erroDisparo, setErroDisparo] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  const consultar = useCallback(async () => {
    try {
      const s = await apiGet<JobStatus>("/api/jobs/relatorio/status");
      setStatus(s);
      return s;
    } catch {
      return null;
    }
  }, []);

  const pararPolling = () => {
    if (timer.current != null) {
      window.clearInterval(timer.current);
      timer.current = null;
    }
  };

  const iniciarPolling = useCallback(() => {
    pararPolling();
    timer.current = window.setInterval(async () => {
      const s = await consultar();
      if (s && s.estado !== "running") pararPolling();
    }, 2000);
  }, [consultar]);

  useEffect(() => {
    consultar().then((s) => {
      if (s?.estado === "running") iniciarPolling();
    });
    return pararPolling;
  }, [consultar, iniciarPolling]);

  const disparar = useCallback(async () => {
    setErroDisparo(null);
    const { status: http, body } = await apiPost<{ detail?: string }>(
      "/api/jobs/relatorio",
    );
    if (http === 409) {
      setErroDisparo("Já existe uma geração em andamento.");
    } else if (http !== 202) {
      setErroDisparo((body as { detail?: string } | null)?.detail ?? `Erro ${http}`);
      return;
    }
    await consultar();
    iniciarPolling();
  }, [consultar, iniciarPolling]);

  return { status, disparar, erroDisparo, rodando: status?.estado === "running" };
}
