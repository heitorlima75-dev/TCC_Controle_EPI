import re
import secrets
from pathlib import Path

import qrcode


PASTA_PROJETO = Path(__file__).resolve().parents[2]
PASTA_QRCODES = PASTA_PROJETO / "storage" / "qrcodes"


def gerar_codigo_qr():
    """Gera um código aleatório e difícil de adivinhar."""

    codigo_aleatorio = secrets.token_urlsafe(24)

    return f"EPI-{codigo_aleatorio}"


def preparar_matricula_para_arquivo(matricula):
    """Remove caracteres inadequados do nome do arquivo."""

    if matricula is None:
        raise ValueError(
            "A matrícula não pode estar vazia."
        )

    matricula = str(matricula).strip()

    if not matricula:
        raise ValueError(
            "A matrícula não pode estar vazia."
        )

    return re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        matricula,
    )


def obter_caminho_qrcode(matricula):
    """Obtém o caminho definitivo do QR Code."""

    matricula_segura = preparar_matricula_para_arquivo(
        matricula
    )

    return (
        PASTA_QRCODES
        / f"qr_{matricula_segura}.png"
    )


def criar_imagem_qrcode(codigo_qr):
    """Cria a imagem do QR Code sem salvá-la."""

    if codigo_qr is None:
        raise ValueError(
            "O código do QR Code não pode estar vazio."
        )

    codigo_qr = str(codigo_qr).strip()

    if not codigo_qr:
        raise ValueError(
            "O código do QR Code não pode estar vazio."
        )

    if len(codigo_qr) > 100:
        raise ValueError(
            "O código do QR Code deve ter "
            "no máximo 100 caracteres."
        )

    qr = qrcode.QRCode(
        version=1,
        error_correction=(
            qrcode.constants.ERROR_CORRECT_M
        ),
        box_size=10,
        border=4,
    )

    qr.add_data(codigo_qr)
    qr.make(fit=True)

    return qr.make_image(
        fill_color="black",
        back_color="white",
    )


def gerar_imagem_qrcode_temporaria(
    codigo_qr,
    matricula,
):
    """
    Gera um arquivo temporário de QR Code.

    O QR definitivo existente não é alterado nesta etapa.
    """

    PASTA_QRCODES.mkdir(
        parents=True,
        exist_ok=True,
    )

    matricula_segura = preparar_matricula_para_arquivo(
        matricula
    )

    identificador_temporario = secrets.token_hex(8)

    caminho_temporario = (
        PASTA_QRCODES
        / (
            f".qr_{matricula_segura}_"
            f"{identificador_temporario}.tmp"
        )
    )

    imagem = criar_imagem_qrcode(
        codigo_qr
    )

    try:
        imagem.save(
            caminho_temporario,
            format="PNG",
        )

    except Exception:
        if caminho_temporario.exists():
            caminho_temporario.unlink()

        raise

    return caminho_temporario


def publicar_imagem_qrcode(
    caminho_temporario,
    matricula,
):
    """
    Substitui atomicamente o QR definitivo pelo temporário.
    """

    caminho_temporario = Path(
        caminho_temporario
    )

    if not caminho_temporario.exists():
        raise FileNotFoundError(
            "A imagem temporária do QR Code "
            "não foi encontrada."
        )

    PASTA_QRCODES.mkdir(
        parents=True,
        exist_ok=True,
    )

    caminho_definitivo = obter_caminho_qrcode(
        matricula
    )

    caminho_temporario.replace(
        caminho_definitivo
    )

    return caminho_definitivo


def gerar_imagem_qrcode(codigo_qr, matricula):
    """
    Gera e publica a imagem PNG do QR Code.

    A imagem antiga só é substituída depois que a nova
    imagem for criada completamente.
    """

    caminho_temporario = (
        gerar_imagem_qrcode_temporaria(
            codigo_qr=codigo_qr,
            matricula=matricula,
        )
    )

    try:
        return publicar_imagem_qrcode(
            caminho_temporario=caminho_temporario,
            matricula=matricula,
        )

    finally:
        if caminho_temporario.exists():
            caminho_temporario.unlink()