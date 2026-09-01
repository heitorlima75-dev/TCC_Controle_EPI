import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")


# ============================================================
# CONEXÃO
# ============================================================

def conectar():
    """Cria uma conexão com o PostgreSQL local ou Neon."""

    modo = os.getenv("DB_MODE", "local").strip().lower()

    if modo == "local":
        url = os.getenv("DATABASE_URL_LOCAL")

    elif modo == "neon":
        url = os.getenv("DATABASE_URL_NEON")

    else:
        raise ValueError(
            "DB_MODE inválido. Utilize 'local' ou 'neon'."
        )

    if not url or not url.strip():
        raise ValueError(
            f"A conexão do banco '{modo}' não foi configurada no .env."
        )

    return psycopg2.connect(
        url.strip(),
        connect_timeout=10,
    )


# ============================================================
# CADASTRAR COLABORADOR
# ============================================================

def cadastrar_colaborador(
    nome,
    setor,
    funcao,
):
    """
    Cadastra um colaborador.

    A matrícula é gerada automaticamente pelo PostgreSQL.

    Retorna:
        dict com os dados do colaborador.
    """

    if nome is None or not str(nome).strip():
        raise ValueError("O nome não pode estar vazio.")

    if setor is None or not str(setor).strip():
        raise ValueError("O setor não pode estar vazio.")

    if funcao is None or not str(funcao).strip():
        raise ValueError("A função não pode estar vazia.")

    nome = str(nome).strip()
    setor = str(setor).strip()
    funcao = str(funcao).strip()

    if len(nome) > 120:
        raise ValueError("O nome deve ter no máximo 120 caracteres.")

    if len(setor) > 80:
        raise ValueError("O setor deve ter no máximo 80 caracteres.")

    if len(funcao) > 80:
        raise ValueError("A função deve ter no máximo 80 caracteres.")

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                INSERT INTO colaboradores (
                    nome,
                    setor,
                    funcao
                )
                VALUES (%s, %s, %s)
                RETURNING
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    ativo,
                    criado_em;
                """,
                (
                    nome,
                    setor,
                    funcao,
                ),
            )

            colaborador = cursor.fetchone()

        conexao.commit()

        return dict(colaborador)

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


# ============================================================
# BUSCAR COLABORADOR POR ID
# ============================================================

def buscar_colaborador_por_id(colaborador_id):
    """Busca um colaborador pelo ID."""

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    ativo,
                    criado_em
                FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

            colaborador = cursor.fetchone()

        return (
            dict(colaborador)
            if colaborador
            else None
        )

    finally:
        conexao.close()


# ============================================================
# BUSCAR COLABORADOR POR MATRÍCULA
# ============================================================

def buscar_colaborador_por_matricula(matricula):
    """Busca um colaborador pela matrícula."""

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    ativo,
                    criado_em
                FROM colaboradores
                WHERE matricula = %s;
                """,
                (matricula,),
            )

            colaborador = cursor.fetchone()

        return (
            dict(colaborador)
            if colaborador
            else None
        )

    finally:
        conexao.close()


# ============================================================
# LISTAR COLABORADORES
# ============================================================

def listar_colaboradores():
    """Lista todos os colaboradores cadastrados."""

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    ativo,
                    criado_em
                FROM colaboradores
                ORDER BY nome;
                """
            )

            colaboradores = cursor.fetchall()

        return [
            dict(colaborador)
            for colaborador in colaboradores
        ]

    finally:
        conexao.close()


# ============================================================
# LISTAR COLABORADORES COM CARTÃO
# ============================================================

def listar_colaboradores_com_cartao():
    """
    Lista todos os colaboradores juntamente com
    o cartão mais recente de cada um.

    Permite ao frontend exibir:
    - dados do colaborador;
    - status do colaborador;
    - cartão;
    - status do cartão;
    - motivo da invalidação.
    """

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    c.id,
                    c.nome,
                    c.matricula,
                    c.setor,
                    c.funcao,
                    c.ativo,
                    c.criado_em,

                    ca.id AS cartao_id,
                    ca.codigo_qr,
                    ca.status AS status_cartao,
                    ca.criado_em AS cartao_criado_em,
                    ca.invalidado_em,
                    ca.motivo_invalidacao

                FROM colaboradores AS c

                LEFT JOIN LATERAL (
                    SELECT
                        id,
                        codigo_qr,
                        status,
                        criado_em,
                        invalidado_em,
                        motivo_invalidacao

                    FROM cartoes_acesso

                    WHERE colaborador_id = c.id

                    ORDER BY id DESC

                    LIMIT 1
                ) AS ca
                    ON TRUE

                ORDER BY c.nome;
                """
            )

            colaboradores = cursor.fetchall()

        return [
            dict(colaborador)
            for colaborador in colaboradores
        ]

    finally:
        conexao.close()


# ============================================================
# ALTERAR STATUS DO COLABORADOR
# ============================================================

def definir_status_colaborador(
    colaborador_id,
    ativo,
):
    """Ativa ou desativa um colaborador."""

    if not isinstance(ativo, bool):
        raise ValueError(
            "O status do colaborador deve ser True ou False."
        )

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                UPDATE colaboradores
                SET ativo = %s
                WHERE id = %s
                RETURNING
                    id,
                    nome,
                    matricula,
                    setor,
                    funcao,
                    ativo,
                    criado_em;
                """,
                (
                    ativo,
                    colaborador_id,
                ),
            )

            colaborador = cursor.fetchone()

        if colaborador is None:
            conexao.rollback()

            raise ValueError(
                "Colaborador não encontrado."
            )

        conexao.commit()

        return dict(colaborador)

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


# ============================================================
# EMITIR CARTÃO
# ============================================================

def emitir_cartao(
    colaborador_id,
    codigo_qr,
):
    """
    Emite um novo cartão para um colaborador.

    O banco permite apenas um cartão VÁLIDO
    por colaborador.
    """

    if codigo_qr is None:
        raise ValueError(
            "O código QR não pode estar vazio."
        )

    codigo_qr = str(codigo_qr).strip()

    if not codigo_qr:
        raise ValueError(
            "O código QR não pode estar vazio."
        )

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            # ------------------------------------------------
            # VERIFICA COLABORADOR
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT
                    id,
                    ativo
                FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

            colaborador = cursor.fetchone()

            if colaborador is None:
                raise ValueError(
                    "Colaborador não encontrado."
                )

            if not colaborador["ativo"]:
                raise ValueError(
                    "Não é possível emitir cartão "
                    "para um colaborador inativo."
                )

            # ------------------------------------------------
            # VERIFICA SE JÁ EXISTE CARTÃO VÁLIDO
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT id
                FROM cartoes_acesso
                WHERE colaborador_id = %s
                  AND status = 'VALIDO';
                """,
                (colaborador_id,),
            )

            cartao_existente = cursor.fetchone()

            if cartao_existente:
                raise ValueError(
                    "O colaborador já possui "
                    "um cartão válido."
                )

            # ------------------------------------------------
            # CRIA NOVO CARTÃO
            # ------------------------------------------------

            cursor.execute(
                """
                INSERT INTO cartoes_acesso (
                    colaborador_id,
                    codigo_qr
                )
                VALUES (%s, %s)
                RETURNING
                    id,
                    colaborador_id,
                    codigo_qr,
                    status,
                    criado_em,
                    invalidado_em,
                    motivo_invalidacao;
                """,
                (
                    colaborador_id,
                    codigo_qr,
                ),
            )

            cartao = cursor.fetchone()

        conexao.commit()

        return dict(cartao)

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


# ============================================================
# BUSCAR CARTÃO PELO QR
# ============================================================

def buscar_cartao_por_qr(codigo_qr):
    """
    Busca qualquer cartão pelo QR Code.

    Inclusive cartões cancelados.

    Isso permite identificar se um cartão
    perdido ou invalidado foi apresentado.
    """

    if codigo_qr is None:
        return None

    codigo_qr = str(codigo_qr).strip()

    if not codigo_qr:
        return None

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    ca.id AS cartao_id,
                    ca.codigo_qr,
                    ca.status AS status_cartao,
                    ca.criado_em AS cartao_criado_em,
                    ca.invalidado_em,
                    ca.motivo_invalidacao,

                    c.id AS colaborador_id,
                    c.nome,
                    c.matricula,
                    c.setor,
                    c.funcao,
                    c.ativo AS colaborador_ativo

                FROM cartoes_acesso AS ca

                INNER JOIN colaboradores AS c
                    ON c.id = ca.colaborador_id

                WHERE ca.codigo_qr = %s;
                """,
                (codigo_qr,),
            )

            cartao = cursor.fetchone()

        return (
            dict(cartao)
            if cartao
            else None
        )

    finally:
        conexao.close()


# ============================================================
# BUSCAR CARTÃO VÁLIDO DO COLABORADOR
# ============================================================

def buscar_cartao_valido_por_colaborador(
    colaborador_id,
):
    """Busca o cartão atualmente válido de um colaborador."""

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT
                    id,
                    colaborador_id,
                    codigo_qr,
                    status,
                    criado_em,
                    invalidado_em,
                    motivo_invalidacao
                FROM cartoes_acesso
                WHERE colaborador_id = %s
                  AND status = 'VALIDO';
                """,
                (colaborador_id,),
            )

            cartao = cursor.fetchone()

        return (
            dict(cartao)
            if cartao
            else None
        )

    finally:
        conexao.close()


# ============================================================
# BUSCAR COLABORADOR POR QR VÁLIDO
# ============================================================

def buscar_colaborador_por_qr(codigo_qr):
    """
    Busca um colaborador através de um cartão válido.

    Retorna None quando:
    - QR não existe;
    - cartão está cancelado;
    - colaborador está inativo.
    """

    cartao = buscar_cartao_por_qr(
        codigo_qr
    )

    if cartao is None:
        return None

    if cartao["status_cartao"] != "VALIDO":
        return None

    if not cartao["colaborador_ativo"]:
        return None

    return {
        "id": cartao["colaborador_id"],
        "nome": cartao["nome"],
        "matricula": cartao["matricula"],
        "setor": cartao["setor"],
        "funcao": cartao["funcao"],
        "ativo": cartao["colaborador_ativo"],
        "codigo_qr": cartao["codigo_qr"],
        "cartao_id": cartao["cartao_id"],
        "status_cartao": cartao["status_cartao"],
    }


# ============================================================
# INVALIDAR CARTÃO
# ============================================================

def invalidar_cartao(
    cartao_id,
    motivo,
):
    """Cancela um cartão de acesso."""

    if motivo is None:
        raise ValueError(
            "Informe o motivo da invalidação."
        )

    motivo = str(motivo).strip()

    if not motivo:
        raise ValueError(
            "Informe o motivo da invalidação."
        )

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                UPDATE cartoes_acesso

                SET
                    status = 'CANCELADO',
                    invalidado_em = CURRENT_TIMESTAMP,
                    motivo_invalidacao = %s

                WHERE id = %s
                  AND status = 'VALIDO'

                RETURNING
                    id,
                    colaborador_id,
                    codigo_qr,
                    status,
                    criado_em,
                    invalidado_em,
                    motivo_invalidacao;
                """,
                (
                    motivo,
                    cartao_id,
                ),
            )

            cartao = cursor.fetchone()

        if cartao is None:
            conexao.rollback()

            raise ValueError(
                "Cartão válido não encontrado."
            )

        conexao.commit()

        return dict(cartao)

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


# ============================================================
# REGISTRAR ACESSO
# ============================================================

def registrar_acesso(
    codigo_qr_lido,
    qr_valido,
    resultado,
    motivo=None,
    colaborador_id=None,
    cartao_id=None,
    capacete_detectado=None,
    oculos_detectado=None,
    confianca_capacete=None,
    confianca_oculos=None,
):
    """Registra uma tentativa de acesso."""

    # --------------------------------------------------------
    # VALIDAÇÃO DO QR
    # --------------------------------------------------------

    if codigo_qr_lido is None:
        raise ValueError(
            "O código QR lido não pode estar vazio."
        )

    codigo_qr_lido = str(
        codigo_qr_lido
    ).strip()

    if not codigo_qr_lido:
        raise ValueError(
            "O código QR lido não pode estar vazio."
        )

    # --------------------------------------------------------
    # VALIDAÇÃO DE QR VÁLIDO
    # --------------------------------------------------------

    if not isinstance(qr_valido, bool):
        raise ValueError(
            "qr_valido deve ser True ou False."
        )

    # --------------------------------------------------------
    # VALIDAÇÃO DO RESULTADO
    # --------------------------------------------------------

    if resultado is None:
        raise ValueError(
            "O resultado deve ser informado."
        )

    resultado = str(
        resultado
    ).strip().upper()

    if resultado not in (
        "LIBERADO",
        "NEGADO",
    ):
        raise ValueError(
            "O resultado deve ser "
            "'LIBERADO' ou 'NEGADO'."
        )

    # --------------------------------------------------------
    # VALIDAÇÃO DA CONFIANÇA DO CAPACETE
    # --------------------------------------------------------

    if confianca_capacete is not None:

        confianca_capacete = float(
            confianca_capacete
        )

        if not 0 <= confianca_capacete <= 1:
            raise ValueError(
                "A confiança do capacete "
                "deve estar entre 0 e 1."
            )

    # --------------------------------------------------------
    # VALIDAÇÃO DA CONFIANÇA DOS ÓCULOS
    # --------------------------------------------------------

    if confianca_oculos is not None:

        confianca_oculos = float(
            confianca_oculos
        )

        if not 0 <= confianca_oculos <= 1:
            raise ValueError(
                "A confiança dos óculos "
                "deve estar entre 0 e 1."
            )

    # --------------------------------------------------------
    # TRATAMENTO DO MOTIVO
    # --------------------------------------------------------

    if motivo is not None:

        motivo = str(
            motivo
        ).strip()

        if not motivo:
            motivo = None

    # --------------------------------------------------------
    # REGISTRA NO POSTGRESQL
    # --------------------------------------------------------

    conexao = conectar()

    try:
        with conexao.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                INSERT INTO registros_acesso (
                    colaborador_id,
                    cartao_id,
                    codigo_qr_lido,
                    qr_valido,
                    capacete_detectado,
                    oculos_detectado,
                    confianca_capacete,
                    confianca_oculos,
                    resultado,
                    motivo
                )
                VALUES (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                RETURNING
                    id,
                    colaborador_id,
                    cartao_id,
                    codigo_qr_lido,
                    qr_valido,
                    capacete_detectado,
                    oculos_detectado,
                    confianca_capacete,
                    confianca_oculos,
                    resultado,
                    motivo,
                    data_hora;
                """,
                (
                    colaborador_id,
                    cartao_id,
                    codigo_qr_lido,
                    qr_valido,
                    capacete_detectado,
                    oculos_detectado,
                    confianca_capacete,
                    confianca_oculos,
                    resultado,
                    motivo,
                ),
            )

            registro = cursor.fetchone()

        conexao.commit()

        return dict(registro)

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()
