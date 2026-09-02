from logging.config import fileConfig

from alembic import context
from sqlalchemy import text

from backend.app import modelos
from backend.app.orm import Base, engine, obter_url_banco


# ============================================================
# CONFIGURAÇÃO DO ALEMBIC
# ============================================================

config = context.config

if config.config_file_name is not None:
    fileConfig(
        config.config_file_name,
        disable_existing_loggers=False,
    )


# ============================================================
# MODELOS GERENCIADOS
# ============================================================

target_metadata = Base.metadata

TABELAS_GERENCIADAS = {
    modelos.Colaborador.__tablename__,
    modelos.CartaoAcesso.__tablename__,
    modelos.RegistroAcesso.__tablename__,
}


def incluir_nome(nome, tipo, nomes_pais):
    """Limita a comparação às tabelas deste projeto."""

    if tipo == "table":
        return nome in TABELAS_GERENCIADAS

    return True


OPCOES_CONTEXTO = {
    "target_metadata": target_metadata,
    "compare_type": True,
    "compare_server_default": False,
    "include_schemas": False,
    "include_name": incluir_nome,
}


# ============================================================
# MODO OFFLINE
# ============================================================

def run_migrations_offline():
    """Gera SQL sem abrir uma conexão com o banco."""

    context.configure(
        url=obter_url_banco(),
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        **OPCOES_CONTEXTO,
    )

    with context.begin_transaction():
        context.run_migrations()


# ============================================================
# MODO ONLINE
# ============================================================

def run_migrations_online():
    """Usa a mesma configuração de conexão do projeto."""

    try:
        with engine.connect() as conexao:
            # Encerra a transação de consulta antes de configurar
            # a transação que será controlada pelo Alembic.
            with conexao.begin():
                esquema = conexao.execute(
                    text("SELECT current_schema()")
                ).scalar_one()

            if esquema != "public":
                raise RuntimeError(
                    "O esquema padrão não é public. "
                    "Revise a conexão antes de continuar."
                )

            context.configure(
                connection=conexao,
                **OPCOES_CONTEXTO,
            )

            with context.begin_transaction():
                context.run_migrations()

    finally:
        engine.dispose()


# ============================================================
# EXECUÇÃO
# ============================================================

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()