import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")


# ============================================================
# BASE DOS MODELOS
# ============================================================

class Base(DeclarativeBase):
    """Classe base dos modelos que representarão as tabelas."""


# ============================================================
# ENDEREÇO DO BANCO
# ============================================================

def obter_url_banco():
    """Lê a mesma configuração utilizada pelo banco.py."""

    modo = os.getenv("DB_MODE", "local").strip().lower()

    if modo == "local":
        endereco = os.getenv("DATABASE_URL_LOCAL")

    elif modo == "neon":
        endereco = os.getenv("DATABASE_URL_NEON")

    else:
        raise ValueError(
            "DB_MODE inválido. Utilize 'local' ou 'neon'."
        )

    if not endereco or not endereco.strip():
        raise ValueError(
            f"A conexão do banco '{modo}' "
            "não foi configurada no .env."
        )

    try:
        url = make_url(endereco.strip())

    except (ArgumentError, ValueError):
        raise ValueError(
            "A URL do banco está em um formato inválido."
        ) from None

    if url.get_backend_name() not in ("postgresql", "postgres"):
        raise ValueError(
            "A conexão precisa utilizar PostgreSQL."
        )

    # Mantém as informações e os parâmetros da conexão.
    # Usa o driver psycopg2, já instalado no projeto.
    return url.set(drivername="postgresql+psycopg2")


# ============================================================
# ENGINE: GERENCIA AS CONEXÕES
# ============================================================

engine = create_engine(
    obter_url_banco(),
    pool_pre_ping=True,
    connect_args={"connect_timeout": 10},
    hide_parameters=True,
)


# ============================================================
# FÁBRICA DE SESSÕES
# ============================================================

SessaoLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)