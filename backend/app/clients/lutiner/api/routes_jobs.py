"""Disparo da automação (ETL + Excel + PDF) e downloads."""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from app.clients.lutiner.jobs.runner import MANAGER

router = APIRouter(prefix="/jobs/relatorio", tags=["jobs"])


@router.post("")
def disparar() -> JSONResponse:
    job_id = MANAGER.iniciar()
    if job_id is None:
        raise HTTPException(status_code=409, detail="Já existe uma geração em andamento.")
    return JSONResponse(status_code=202, content={"jobId": job_id})


@router.get("/status")
def status() -> dict:
    return MANAGER.estado()


def _download(chave: str, media_type: str) -> FileResponse:
    caminho = MANAGER.estado()["arquivos"].get(chave)
    if not caminho or not Path(caminho).exists():
        raise HTTPException(status_code=404,
                            detail=f"Arquivo {chave} ainda não gerado. Execute o job primeiro.")
    p = Path(caminho)
    return FileResponse(p, media_type=media_type, filename=p.name)


@router.get("/download/excel")
def download_excel() -> FileResponse:
    return _download(
        "excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.get("/download/pdf")
def download_pdf() -> FileResponse:
    return _download("pdf", "application/pdf")
