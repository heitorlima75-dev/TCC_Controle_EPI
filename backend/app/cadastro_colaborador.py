from backend.app.banco import (
    cadastrar_colaborador,
    conectar,
    emitir_cartao,
)
from backend.app.gerador_qrcode import (
    gerar_codigo_qr,
    gerar_imagem_qrcode,
)


def remover_colaborador_criado(colaborador_id):
    """
    Remove um colaborador recém-criado caso alguma etapa
    da emissão inicial do cartão falhe.

    Esta função deve ser utilizada apenas durante o cadastro,
    antes que existam registros de acesso para o colaborador.
    """

    conexao = conectar()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM cartoes_acesso
                WHERE colaborador_id = %s;
                """,
                (colaborador_id,),
            )

            cursor.execute(
                """
                DELETE FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


def cadastrar_colaborador_com_qrcode(
    nome,
    setor,
    funcao,
):
    """
    Cadastra um colaborador e emite seu primeiro cartão.

    A matrícula é gerada automaticamente pelo PostgreSQL.

    Fluxo:
        1. valida os dados;
        2. cadastra colaborador;
        3. recebe matrícula automática;
        4. gera código QR;
        5. gera imagem do QR;
        6. registra o cartão no banco.

    Retorna:
        dict contendo:
        - colaborador;
        - cartao;
        - caminho_qrcode.
    """

    # ========================================================
    # TRATAMENTO DOS DADOS
    # ========================================================

    if nome is None:
        nome = ""

    if setor is None:
        setor = ""

    if funcao is None:
        funcao = ""

    nome = str(nome).strip()
    setor = str(setor).strip()
    funcao = str(funcao).strip()

    # ========================================================
    # VALIDAÇÕES
    # ========================================================

    if not nome:
        raise ValueError(
            "O nome não pode estar vazio."
        )

    if not setor:
        raise ValueError(
            "O setor não pode estar vazio."
        )

    if not funcao:
        raise ValueError(
            "A função não pode estar vazia."
        )

    if len(nome) > 120:
        raise ValueError(
            "O nome deve ter no máximo 120 caracteres."
        )

    if len(setor) > 80:
        raise ValueError(
            "O setor deve ter no máximo 80 caracteres."
        )

    if len(funcao) > 80:
        raise ValueError(
            "A função deve ter no máximo 80 caracteres."
        )

    colaborador = None
    caminho_qrcode = None

    try:

        # ====================================================
        # CADASTRA COLABORADOR
        # ====================================================

        colaborador = cadastrar_colaborador(
            nome=nome,
            setor=setor,
            funcao=funcao,
        )

        matricula = colaborador["matricula"]

        # ====================================================
        # GERA CÓDIGO QR
        # ====================================================

        codigo_qr = gerar_codigo_qr()

        # ====================================================
        # GERA IMAGEM DO QR CODE
        # ====================================================

        caminho_qrcode = gerar_imagem_qrcode(
            codigo_qr=codigo_qr,
            matricula=matricula,
        )

        # ====================================================
        # REGISTRA CARTÃO NO BANCO
        # ====================================================

        cartao = emitir_cartao(
            colaborador_id=colaborador["id"],
            codigo_qr=codigo_qr,
        )

        # ====================================================
        # RETORNO
        # ====================================================

        return {
            "colaborador": colaborador,
            "cartao": cartao,
            "caminho_qrcode": str(caminho_qrcode),
        }

    except Exception:

        # Remove o QR caso tenha sido criado.
        if (
            caminho_qrcode is not None
            and caminho_qrcode.exists()
        ):
            caminho_qrcode.unlink()

        # Remove o colaborador caso tenha sido
        # criado parcialmente.
        if colaborador is not None:
            remover_colaborador_criado(
                colaborador["id"]
            )

        raise
