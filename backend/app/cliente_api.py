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


def enviar_requisicao_api(
    caminho,
    dados,
):
    """Envia uma requisição POST autenticada para a API."""

    url = (
        f"{obter_url_api()}"
        f"{caminho}"
    )

    try:
        resposta = requests.post(
            url,
            json=dados,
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
        conteudo = resposta.json()

    except ValueError:
        return {
            "status": "RESPOSTA_INVALIDA",
            "mensagem": (
                "A API respondeu em um formato inválido."
            ),
            "qr_valido": False,
            "http_status": resposta.status_code,
        }

    if not isinstance(conteudo, dict):
        return {
            "status": "RESPOSTA_INVALIDA",
            "mensagem": (
                "A API respondeu em um formato inválido."
            ),
            "qr_valido": False,
            "http_status": resposta.status_code,
        }

    conteudo["http_status"] = resposta.status_code

    return conteudo


def validar_codigo_qr(codigo_qr):
    """Valida e normaliza um código QR."""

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

    return codigo_qr


def validar_confianca(
    valor,
    nome,
):
    """Valida uma confiança opcional entre zero e um."""

    if valor is None:
        return None

    if isinstance(valor, bool):
        raise ValueError(
            f"{nome} deve ser um número entre 0 e 1."
        )

    try:
        valor = float(valor)

    except (TypeError, ValueError, OverflowError) as erro:
        raise ValueError(
            f"{nome} deve ser um número entre 0 e 1."
        ) from erro

    if not 0 <= valor <= 1:
        raise ValueError(
            f"{nome} deve ser um número entre 0 e 1."
        )

    return valor


def validar_qrcode_api(codigo_qr):
    """
    Envia um QR Code para validação pela API Flask.

    Respostas 403 e 404 representam recusas normais.
    Falhas de rede retornam API_INDISPONIVEL.
    """

    codigo_qr = validar_codigo_qr(
        codigo_qr
    )

    return enviar_requisicao_api(
        caminho="/api/validar-qrcode",
        dados={
            "codigo_qr": codigo_qr,
        },
    )


def registrar_acesso_api(
    codigo_qr,
    capacete_detectado,
    oculos_detectado,
    confianca_capacete=None,
    confianca_oculos=None,
):
    """
    Envia para a API o resultado da verificação dos EPIs.

    A decisão final de LIBERADO ou NEGADO é calculada
    pelo backend, e não pelo cliente da câmera.
    """

    codigo_qr = validar_codigo_qr(
        codigo_qr
    )

    if not isinstance(
        capacete_detectado,
        bool,
    ):
        raise ValueError(
            "capacete_detectado deve ser "
            "True ou False."
        )

    if not isinstance(
        oculos_detectado,
        bool,
    ):
        raise ValueError(
            "oculos_detectado deve ser "
            "True ou False."
        )

    confianca_capacete = validar_confianca(
        confianca_capacete,
        "A confiança do capacete",
    )

    confianca_oculos = validar_confianca(
        confianca_oculos,
        "A confiança dos óculos",
    )

    return enviar_requisicao_api(
        caminho="/api/registrar-acesso",
        dados={
            "codigo_qr": codigo_qr,
            "capacete_detectado": (
                capacete_detectado
            ),
            "oculos_detectado": (
                oculos_detectado
            ),
            "confianca_capacete": (
                confianca_capacete
            ),
            "confianca_oculos": (
                confianca_oculos
            ),
        },
    )