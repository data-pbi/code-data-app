"""Descoberta dos modulos de cliente.

Toda pasta em `app/clients/<slug>/` que expuser `CLIENTE` entra na aplicacao
automaticamente. Adicionar um cliente novo nao toca no main.py: cria-se a
pasta com o manifesto e ele aparece montado em `/api/c/<slug>/...`.
"""
import importlib
import pkgutil

from app.clients.base import Cliente


def descobrir() -> dict[str, Cliente]:
    """Mapa slug -> Cliente, na ordem alfabetica das pastas."""
    import app.clients as pacote

    encontrados: dict[str, Cliente] = {}
    for modulo in pkgutil.iter_modules(pacote.__path__):
        if not modulo.ispkg:
            continue  # base.py e registry.py nao sao clientes
        importado = importlib.import_module(f"app.clients.{modulo.name}")
        cliente = getattr(importado, "CLIENTE", None)
        if cliente is None:
            continue  # pasta sem manifesto: ignorada em silencio
        if cliente.slug != modulo.name:
            raise RuntimeError(
                f"O cliente em app/clients/{modulo.name} declara slug"
                f" '{cliente.slug}' — pasta e slug precisam coincidir."
            )
        encontrados[cliente.slug] = cliente
    return dict(sorted(encontrados.items()))
