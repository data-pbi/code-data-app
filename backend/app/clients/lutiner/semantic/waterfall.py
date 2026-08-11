"""Cascata do resultado (5 passos), igual ao waterfall do Power BI."""
from app.core.data.filters import Filtro
from app.core.data.loader import DataStore
from app.clients.lutiner.semantic.dre import agregar


def waterfall(store: DataStore, filtro: Filtro) -> dict:
    v = agregar(store, filtro)
    passos = [
        {"nome": "Vendas", "valor": v[1], "tipo": "inicial"},
        {"nome": "Custos até a Margem", "valor": -(v[5] + v[6]), "tipo": "delta"},
        {"nome": "Custos das Equipes", "valor": -(v[8] + v[9] + v[10]), "tipo": "delta"},
        {"nome": "Custos da Operação", "valor": -(v[12] + v[13] + v[14]), "tipo": "delta"},
        {"nome": "Rateio Com/Adm/Fin", "valor": -v[16], "tipo": "delta"},
        {"nome": "Resultado antes IR e CSLL", "valor": v[17], "tipo": "total"},
    ]
    for p in passos:
        p["valor"] = round(p["valor"], 2)
    return {"passos": passos}
