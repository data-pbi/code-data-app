"""Contrato de um modulo de cliente.

Um cliente e um pacote em `app/clients/<slug>/` que expoe uma constante
`CLIENTE` do tipo abaixo. O nucleo (auth, comentarios, jobs, loader) nao sabe
nada sobre nenhum cliente especifico — a dependencia so aponta nesta direcao:

    app/clients/lutiner  ->  app/core     (permitido)
    app/core             ->  app/clients  (proibido)

Se algum import do core precisar de um cliente, a separacao vazou.
"""
from collections.abc import Callable
from dataclasses import dataclass, field

from fastapi import APIRouter


@dataclass(frozen=True)
class Cliente:
    """Manifesto do cliente lido pelo registry no startup."""

    slug: str                      # identificador na URL e na pasta de dados
    nome: str                      # nome de exibicao ("Grupo Lutiner")
    routers: tuple[APIRouter, ...] = field(default_factory=tuple)
    #  aquece caches caros no startup (ler CSVs, montar o grao da DRE)
    aquecer: Callable[[], None] | None = None
