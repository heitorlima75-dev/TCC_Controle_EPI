import json
import os
from html import escape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(
    PASTA_PROJETO / ".env",
    override=True,
)


URL_API_BREVO = "https://api.brevo.com/v3/smtp/email"

# Evita que uma falha externa deixe o servidor do Render
# bloqueado por muito tempo.
TEMPO_LIMITE_SEGUNDOS = 4


class ConfiguracaoEmailErro(RuntimeError):
    """Indica configuração de e-mail ausente ou inválida."""


class EnvioEmailErro(RuntimeError):
    """Indica falha durante o envio de um e-mail."""


def obter_configuracao_email():
    """Lê e valida as configurações da API do Brevo."""

    chave_api = os.getenv(
        "BREVO_API_KEY",
        "",
    ).strip()

    remetente = os.getenv(
        "EMAIL_REMETENTE",
        "",
    ).strip()

    nome_remetente = os.getenv(
        "EMAIL_NOME_REMETENTE",
        "Controle EPI",
    ).strip()

    configuracoes_obrigatorias = {
        "BREVO_API_KEY": chave_api,
        "EMAIL_REMETENTE": remetente,
    }

    ausentes = [
        nome
        for nome, valor in configuracoes_obrigatorias.items()
        if not valor
    ]

    if ausentes:
        raise ConfiguracaoEmailErro(
            "Configurações de e-mail ausentes: "
            + ", ".join(ausentes)
        )

    return {
        "chave_api": chave_api,
        "remetente": remetente,
        "nome_remetente": nome_remetente,
    }


def enviar_email(
    destinatario,
    assunto,
    texto,
    html=None,
):
    """Envia um e-mail usando a API HTTPS do Brevo."""

    configuracao = obter_configuracao_email()

    destinatario = str(destinatario).strip()
    assunto = str(assunto).strip()
    texto = str(texto)

    if not destinatario:
        raise EnvioEmailErro(
            "O destinatário do e-mail não foi informado."
        )

    if not assunto:
        raise EnvioEmailErro(
            "O assunto do e-mail não foi informado."
        )

    dados = {
        "sender": {
            "name": configuracao["nome_remetente"],
            "email": configuracao["remetente"],
        },
        "to": [
            {
                "email": destinatario,
            }
        ],
        "subject": assunto,
        "textContent": texto,
    }

    if html:
        dados["htmlContent"] = str(html)

    corpo_requisicao = json.dumps(
        dados,
        ensure_ascii=False,
    ).encode("utf-8")

    requisicao = Request(
        URL_API_BREVO,
        data=corpo_requisicao,
        headers={
            "accept": "application/json",
            "api-key": configuracao["chave_api"],
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(
            requisicao,
            timeout=TEMPO_LIMITE_SEGUNDOS,
        ) as resposta:
            codigo_http = resposta.getcode()

            if codigo_http < 200 or codigo_http >= 300:
                raise EnvioEmailErro(
                    "O Brevo recusou o envio do e-mail."
                )

            resposta.read()

    except HTTPError as erro:
        raise EnvioEmailErro(
            "Não foi possível enviar o e-mail "
            f"(Brevo HTTP {erro.code})."
        ) from erro

    except (
        URLError,
        TimeoutError,
        OSError,
    ) as erro:
        raise EnvioEmailErro(
            "Não foi possível conectar ao serviço de e-mail."
        ) from erro


def enviar_email_recuperacao(
    destinatario,
    link_recuperacao,
    validade_minutos,
):
    """Envia o link temporário para redefinição da senha."""

    link_seguro = escape(
        link_recuperacao,
        quote=True,
    )

    assunto = (
        "Recuperação de senha - Controle EPI"
    )

    texto = (
        "Olá,\n\n"
        "Recebemos uma solicitação para redefinir "
        "a senha administrativa do Controle EPI.\n\n"
        f"Acesse o link abaixo:\n{link_recuperacao}\n\n"
        f"O link é válido por {validade_minutos} minutos "
        "e poderá ser utilizado apenas uma vez.\n\n"
        "Se você não solicitou a alteração, ignore "
        "esta mensagem.\n\n"
        "Controle EPI"
    )

    html = f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <body style="
        margin: 0;
        padding: 24px;
        background: #f1f5f9;
        font-family: Arial, sans-serif;
        color: #0f172a;
    ">
        <div style="
            max-width: 560px;
            margin: 0 auto;
            padding: 32px;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
        ">
            <h1 style="
                margin-top: 0;
                font-size: 24px;
            ">
                Controle EPI
            </h1>

            <p>
                Recebemos uma solicitação para redefinir
                sua senha administrativa.
            </p>

            <p style="margin: 28px 0;">
                <a
                    href="{link_seguro}"
                    style="
                        display: inline-block;
                        padding: 14px 22px;
                        background: #2563eb;
                        color: #ffffff;
                        text-decoration: none;
                        border-radius: 8px;
                        font-weight: bold;
                    "
                >
                    Redefinir minha senha
                </a>
            </p>

            <p>
                Este link é válido por
                <strong>{validade_minutos} minutos</strong>
                e poderá ser utilizado apenas uma vez.
            </p>

            <p style="
                color: #64748b;
                font-size: 14px;
            ">
                Se você não solicitou essa alteração,
                ignore esta mensagem.
            </p>
        </div>
    </body>
    </html>
    """

    enviar_email(
        destinatario=destinatario,
        assunto=assunto,
        texto=texto,
        html=html,
    )