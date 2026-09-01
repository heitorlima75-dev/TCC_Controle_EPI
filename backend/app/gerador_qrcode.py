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
        raise ValueError("A matrícula não pode estar vazia.")

    matricula = str(matricula).strip()

    if not matricula:
        raise ValueError("A matrícula não pode estar vazia.")

    return re.sub(r"[^a-zA-Z0-9_-]", "_", matricula)


def gerar_imagem_qrcode(codigo_qr, matricula):
    """Gera a imagem PNG do QR Code de um colaborador."""

    if codigo_qr is None:
        raise ValueError("O código do QR Code não pode estar vazio.")

    codigo_qr = str(codigo_qr).strip()

    if not codigo_qr:
        raise ValueError("O código do QR Code não pode estar vazio.")

    PASTA_QRCODES.mkdir(parents=True, exist_ok=True)

    matricula_segura = preparar_matricula_para_arquivo(matricula)
    caminho_arquivo = PASTA_QRCODES / f"qr_{matricula_segura}.png"

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )

    qr.add_data(codigo_qr)
    qr.make(fit=True)

    imagem = qr.make_image(
        fill_color="black",
        back_color="white",
    )

    imagem.save(caminho_arquivo)

    return caminho_arquivo
