"""Job em background: ETL → gerador do Excel → PDF, com exclusão mútua.

Invoca os dois scripts Python diretamente (nunca o .bat, que termina em
`pause`). O estado sobrevive entre requests e é lido por polling.
"""
import datetime as dt
import subprocess
import sys
import threading
import uuid
from pathlib import Path

from app import config
from app.core.data.loader import STORE
from app.clients.lutiner.jobs import pdf_export

_TIMEOUT_SCRIPT = 600  # segundos por script


def _agora() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _excel_mais_recente() -> Path:
    """O gerador grava 'Resultado MM.AAAA matriz.xlsx' — mas pode haver cópias
    ('(1)'); escolhe sempre o .xlsx com mtime mais recente."""
    candidatos = list(config.DIR_GERADAS.glob("*.xlsx"))
    if not candidatos:
        raise RuntimeError(f"nenhum .xlsx encontrado em {config.DIR_GERADAS}")
    return max(candidatos, key=lambda p: p.stat().st_mtime)


class JobManager:
    def __init__(self) -> None:
        self._exec_lock = threading.Lock()
        self._estado_lock = threading.Lock()
        self._estado: dict = {"estado": "idle", "etapa": None, "progresso": 0,
                              "logs": [], "inicio": None, "fim": None,
                              "arquivos": {"excel": None, "pdf": None},
                              "erro": None, "jobId": None}

    # -- estado -----------------------------------------------------------
    def estado(self) -> dict:
        with self._estado_lock:
            return {**self._estado, "logs": list(self._estado["logs"]),
                    "arquivos": dict(self._estado["arquivos"])}

    def _set(self, **kw) -> None:
        with self._estado_lock:
            self._estado.update(kw)

    def _log(self, msg: str) -> None:
        with self._estado_lock:
            self._estado["logs"].append(f"[{_agora()}] {msg}")

    # -- execução ---------------------------------------------------------
    def iniciar(self) -> str | None:
        """Dispara o job; retorna jobId ou None se já houver um em execução."""
        if not self._exec_lock.acquire(blocking=False):
            return None
        job_id = uuid.uuid4().hex[:8]
        self._set(estado="running", etapa="etl", progresso=2, logs=[],
                  inicio=_agora(), fim=None, erro=None, jobId=job_id,
                  arquivos={"excel": None, "pdf": None})
        threading.Thread(target=self._executar, daemon=True).start()
        return job_id

    def _rodar_script(self, script: Path, rotulo: str) -> None:
        self._log(f"Iniciando {rotulo}: {script.name}")
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(config.ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=_TIMEOUT_SCRIPT)
        for linha in (proc.stdout or "").splitlines()[-15:]:
            if linha.strip():
                self._log(f"  {linha.strip()}")
        if proc.returncode != 0:
            stderr = (proc.stderr or "").strip().splitlines()[-10:]
            raise RuntimeError(f"{rotulo} falhou (código {proc.returncode}): "
                               + " | ".join(stderr))
        self._log(f"{rotulo} concluído.")

    def _executar(self) -> None:
        try:
            self._rodar_script(config.SCRIPT_ETL, "ETL das planilhas padrão")
            self._set(etapa="gerador", progresso=45)

            self._rodar_script(config.SCRIPT_GERADOR, "Gerador do Excel de resultado")
            self._set(etapa="pdf", progresso=85)

            excel = _excel_mais_recente()
            pdf = excel.with_suffix(".pdf")
            via = pdf_export.exportar(excel, pdf, STORE)
            self._log(f"PDF gerado via {via}: {pdf.name}")

            self._set(estado="done", etapa=None, progresso=100, fim=_agora(),
                      arquivos={"excel": str(excel), "pdf": str(pdf)})
            self._log("Job concluído com sucesso.")
        except Exception as exc:
            self._log(f"ERRO: {exc}")
            self._set(estado="error", etapa=None, fim=_agora(), erro=str(exc))
        finally:
            self._exec_lock.release()


MANAGER = JobManager()
