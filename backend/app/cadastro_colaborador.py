from backend.app.banco import (
    buscar_colaborador_por_id,
    cadastrar_colaborador,
    conectar,
    emitir_cartao,
    substituir_cartao,
)
from backend.app.gerador_qrcode import (
    gerar_codigo_qr,
    gerar_imagem_qrcode,
    gerar_imagem_qrcode_temporaria,
    publicar_imagem_qrcode,
)


def remover_colaborador_criado(colaborador_id):
    """
    Remove um colaborador recém-criado caso alguma etapa
    da emissão inicial do cartão falhe.

    Deve ser utilizada apenas durante o cadastro inicial,
    antes que existam registros de acesso.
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
    """

    if nome is None:
        nome = ""

    if setor is None:
        setor = ""

    if funcao is None:
        funcao = ""

    nome = str(nome).strip()
    setor = str(setor).strip()
    funcao = str(funcao).strip()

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
        colaborador = cadastrar_colaborador(
            nome=nome,
            setor=setor,
            funcao=funcao,
        )

        matricula = colaborador["matricula"]

        codigo_qr = gerar_codigo_qr()

        caminho_qrcode = gerar_imagem_qrcode(
            codigo_qr=codigo_qr,
            matricula=matricula,
        )

        cartao = emitir_cartao(
            colaborador_id=colaborador["id"],
            codigo_qr=codigo_qr,
        )

        return {
            "colaborador": colaborador,
            "cartao": cartao,
            "caminho_qrcode": str(
                caminho_qrcode
            ),
        }

    except Exception:
        if (
            caminho_qrcode is not None
            and caminho_qrcode.exists()
        ):
            caminho_qrcode.unlink()

        if colaborador is not None:
            remover_colaborador_criado(
                colaborador["id"]
            )

        raise


def reemitir_cartao_com_qrcode(
    colaborador_id,
    motivo="Reemissão solicitada pelo sistema.",
):
    """
    Cancela o cartão atual e emite um novo QR Code.

    A nova imagem é preparada antes da alteração do banco.
    O arquivo definitivo só é substituído depois que a
    troca dos cartões for concluída.
    """

    colaborador = buscar_colaborador_por_id(
        colaborador_id
    )

    if colaborador is None:
        raise ValueError(
            "Colaborador não encontrado."
        )

    if not colaborador["ativo"]:
        raise ValueError(
            "Não é possível reemitir o cartão "
            "de um colaborador inativo."
        )

    motivo = (
        str(motivo).strip()
        if motivo is not None
        else ""
    )

    if not motivo:
        raise ValueError(
            "Informe o motivo da reemissão."
        )

    if len(motivo) > 255:
        raise ValueError(
            "O motivo deve ter no máximo 255 caracteres."
        )

    novo_codigo_qr = gerar_codigo_qr()

    caminho_temporario = (
        gerar_imagem_qrcode_temporaria(
            codigo_qr=novo_codigo_qr,
            matricula=colaborador["matricula"],
        )
    )

    try:
        resultado_troca = substituir_cartao(
            colaborador_id=colaborador_id,
            novo_codigo_qr=novo_codigo_qr,
            motivo=motivo,
        )

    except Exception:
        if caminho_temporario.exists():
            caminho_temporario.unlink()

        raise

    try:
        caminho_qrcode = publicar_imagem_qrcode(
            caminho_temporario=caminho_temporario,
            matricula=colaborador["matricula"],
        )

        imagem_atualizada = True
        aviso = None

    except Exception:
        if caminho_temporario.exists():
            caminho_temporario.unlink()

        caminho_qrcode = None
        imagem_atualizada = False

        aviso = (
            "O novo cartão foi emitido, mas a imagem "
            "local não pôde ser atualizada. O QR Code "
            "ainda pode ser visualizado pelo sistema."
        )

    finally:
        if caminho_temporario.exists():
            caminho_temporario.unlink()

    return {
        "colaborador": colaborador,
        "cartao_anterior": (
            resultado_troca["cartao_anterior"]
        ),
        "cartao_novo": (
            resultado_troca["cartao_novo"]
        ),
        "caminho_qrcode": (
            str(caminho_qrcode)
            if caminho_qrcode is not None
            else None
        ),
        "imagem_atualizada": imagem_atualizada,
        "aviso": aviso,
    }