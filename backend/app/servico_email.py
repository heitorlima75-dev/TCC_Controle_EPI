import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape
from pathlib import Path

from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")


class ConfiguracaoEmailErro(RuntimeError):
    """Indica configuração de e-mail ausente ou inválida."""


class EnvioEmailErro(RuntimeError):
    """Indica falha durante o envio de um e-mail."""


def interpretar_booleano(valor):
    """Converte uma configuração textual em booleano."""

    return str(valor).strip().lower() in {
        "1",
        "true",
        "sim",
        "yes",
        "on",
    }


def obter_configuracao_email():
    """Lê e valida as configurações SMTP."""

    host = os.getenv(
        "SMTP_HOST",
        "",
    ).strip()

    porta_texto = os.getenv(
        "SMTP_PORT",
        "587",
    ).strip()

    usuario = os.getenv(
        "SMTP_USERNAME",
        "",
    ).strip()

    senha = os.getenv(
        "SMTP_PASSWORD",
        "",
    ).replace(" ", "").strip()

    remetente = os.getenv(
        "EMAIL_REMETENTE",
        "",
    ).strip()

    nome_remetente = os.getenv(
        "EMAIL_NOME_REMETENTE",
        "Controle EPI",
    ).strip()

    usar_tls = interpretar_booleano(
        os.getenv(
            "SMTP_USE_TLS",
            "true",
        )
    )

    try:
        porta = int(porta_texto)

    except ValueError:
        raise ConfiguracaoEmailErro(
            "SMTP_PORT precisa ser um número inteiro."
        ) from None

    configuracoes_obrigatorias = {
        "SMTP_HOST": host,
        "SMTP_USERNAME": usuario,
        "SMTP_PASSWORD": senha,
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
        "host": host,
        "porta": porta,
        "usuario": usuario,
        "senha": senha,
        "remetente": remetente,
        "nome_remetente": nome_remetente,
        "usar_tls": usar_tls,
    }


def enviar_email(
    destinatario,
    assunto,
    texto,
    html=None,
):
    """Envia um e-mail utilizando o servidor SMTP configurado."""

    configuracao = obter_configuracao_email()

    mensagem = EmailMessage()

    mensagem["Subject"] = assunto

    mensagem["From"] = formataddr(
        (
            configuracao["nome_remetente"],
            configuracao["remetente"],
        )
    )

    mensagem["To"] = destinatario

    mensagem.set_content(texto)

    if html:
        mensagem.add_alternative(
            html,
            subtype="html",
        )

    contexto_tls = ssl.create_default_context()

    try:
        with smtplib.SMTP(
            configuracao["host"],
            configuracao["porta"],
            timeout=20,
        ) as servidor:
            servidor.ehlo()

            if configuracao["usar_tls"]:
                servidor.starttls(
                    context=contexto_tls
                )

                servidor.ehlo()

            servidor.login(
                configuracao["usuario"],
                configuracao["senha"],
            )

            servidor.send_message(mensagem)

    except (
        OSError,
        smtplib.SMTPException,
    ) as erro:
        raise EnvioEmailErro(
            "Não foi possível enviar o e-mail."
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