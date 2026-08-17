import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv


# Localiza o arquivo .env na pasta principal do projeto
PASTA_PROJETO = Path(__file__).resolve().parent.parent
load_dotenv(PASTA_PROJETO / ".env")


def conectar():
    """Cria uma conexão com o PostgreSQL local ou com o Neon."""

    modo = os.getenv("DB_MODE", "local").lower()

    if modo == "local":
        url = os.getenv("DATABASE_URL_LOCAL")
    elif modo == "neon":
        url = os.getenv("DATABASE_URL_NEON")
    else:
        raise ValueError("DB_MODE deve ser 'local' ou 'neon'.")

    if not url:
        raise ValueError(f"A conexão do banco '{modo}' não foi configurada.")

    return psycopg2.connect(url)