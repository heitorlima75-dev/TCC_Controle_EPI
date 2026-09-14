import os
from pathlib import Path

import requests
from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(
    PASTA_PROJETO / ".env"
)


def obter_url_api():
    """Obtém e valida o endereço principal da API."""

    url = os.getenv(
        "API_BASE_URL",
        "http://127.0.0.1:5000",
    ).strip().rstrip("/")

    if not url.startswith(
        (
            "http://",
            "https://",
        )
    ):
        raise ValueError(
            "API_BASE_URL deve começar com "
            "http:// ou https://."
        )

    return url


def obter_timeout_api():
    """Obtém o tempo máximo de espera da API."""

    valor = os.getenv(
        "API_TIMEOUT",
        "10",
    ).strip()

    try:
        timeout = float(valor)

    except ValueError as erro:
        raise ValueError(
            "API_TIMEOUT deve ser um número "
            "maior que zero."
        ) from erro

    if timeout <= 0:
        raise ValueError(
            "API_TIMEOUT deve ser um número "
            "maior que zero."
        )

    return timeout


def obter_chave_api():
    """Obtém a chave utilizada pelo cliente da câmera."""

    chave = os.getenv(
        "API_KEY",
        "",
    ).strip()

    if not chave:
        raise ValueError(
            "API_KEY não foi configurada no arquivo .env."
        )

    if len(chave) < 32:
        raise ValueError(
            "API_KEY deve possuir pelo menos "
            "32 caracteres."
        )

    return chave


def validar_qrcode_api(codigo_qr):
    """
    Envia um QR Code para validação pela API Flask.

    Respostas 403 e 404 representam recusas normais.
    Falhas de rede retornam API_INDISPONIVEL.
    """

    if codigo_qr is None:
        codigo_qr = ""

    codigo_qr = str(codigo_qr).strip()

    if not codigo_qr:
        raise ValueError(
            "O código do QR Code não pode estar vazio."
        )

    if len(codigo_qr) > 100:
        raise ValueError(
            "O código do QR Code deve ter no máximo "
            "100 caracteres."
        )

    url = (
        f"{obter_url_api()}"
        "/api/validar-qrcode"
    )

    try:
        resposta = requests.post(
            url,
            json={
                "codigo_qr": codigo_qr,
            },
            headers={
                "Authorization": (
                    f"Bearer {obter_chave_api()}"
                ),
            },
            timeout=obter_timeout_api(),
        )

    except requests.RequestException as erro:
        return {
            "status": "API_INDISPONIVEL",
            "mensagem": (
                "Não foi possível comunicar com a API."
            ),
            "qr_valido": False,
            "http_status": None,
            "erro_tecnico": str(erro),
        }

    try:
        dados = resposta.json()

    except ValueError:
        return {
            "status": "RESPOSTA_INVALIDA",
            "mensagem": (
                "A API respondeu em um formato inválido."
            ),
            "qr_valido": False,
            "http_status": resposta.status_code,
        }

    if not isinstance(dados, dict):
        return {
            "status": "RESPOSTA_INVALIDA",
            "mensagem": (
                "A API respondeu em um formato inválido."
            ),
            "qr_valido": False,
            "http_status": resposta.status_code,
        }

    dados["http_status"] = resposta.status_code

    return dados