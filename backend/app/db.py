"""Conexao com o SQLite da aplicacao (usuarios + comentarios).

Um arquivo so: a FK de autor dos comentarios aponta para `usuarios(id)` e
chaves estrangeiras nao atravessam bancos diferentes no SQLite.

Uma conexao por operacao — simples e seguro entre as threads do FastAPI.
"""
import sqlite3

from app import config


def conectar() -> sqlite3.Connection:
    # config.DB_USUARIOS e lido a cada chamada de proposito: os testes
    # reapontam a constante para um arquivo temporario.
    con = sqlite3.connect(config.DB_USUARIOS)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON;")
    # WAL: durante a reuniao varias pessoas leem enquanto um gestor escreve.
    con.execute("PRAGMA journal_mode = WAL;")
    return con
