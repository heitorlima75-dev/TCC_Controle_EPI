import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor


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


def cadastrar_colaborador(nome, matricula, setor, funcao, codigo_qr):
    """Cadastra um colaborador e devolve seus dados."""

    conexao = conectar()

    try:
        with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                INSERT INTO colaboradores (
                    nome,
                    matricula,
                    setor,
                    funcao,
                    codigo_qr
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    codigo_qr,
                    ativo,
                    criado_em;
                """,
                (nome, matricula, setor, funcao, codigo_qr),
            )

            colaborador = cursor.fetchone()

        conexao.commit()
        return dict(colaborador)

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


def buscar_colaborador_por_matricula(matricula):
    """Busca um colaborador pela matrícula."""

    conexao = conectar()

    try:
        with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    codigo_qr,
                    ativo,
                    criado_em
                FROM colaboradores
                WHERE matricula = %s;
                """,
                (matricula,),
            )

            colaborador = cursor.fetchone()

        return dict(colaborador) if colaborador else None

    finally:
        conexao.close()


def buscar_colaborador_por_qr(codigo_qr):
    """Busca um colaborador ativo pelo código do QR Code."""

    conexao = conectar()

    try:
        with conexao.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    codigo_qr,
                    ativo,
                    criado_em
                FROM colaboradores
                WHERE codigo_qr = %s
                  AND ativo = TRUE;
                """,
                (codigo_qr,),
            )

            colaborador = cursor.fetchone()

        return dict(colaborador) if colaborador else None

    finally:
        conexao.close()