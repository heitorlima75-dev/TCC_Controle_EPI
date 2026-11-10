import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from flask import (
    current_app,
    render_template,
    request,
)
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from backend.app.modelos import (
    Administrador,
    TokenRecuperacaoSenha,
)
from backend.app.orm import SessaoLocal

from backend.app.servico_email import (
    ConfiguracaoEmailErro,
    EnvioEmailErro,
    enviar_email_recuperacao,
)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def gerar_hash_token(token):
    """Gera o hash SHA-256 do token de recuperação."""

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def obter_validade_token():
    """Obtém a validade configurada para o token."""

    valor = os.getenv(
        "TOKEN_RECUPERACAO_MINUTOS",
        "15",
    ).strip()

    try:
        minutos = int(valor)

    except ValueError:
        raise RuntimeError(
            "TOKEN_RECUPERACAO_MINUTOS precisa "
            "ser um número inteiro."
        ) from None

    if minutos < 5 or minutos > 60:
        raise RuntimeError(
            "A validade do token precisa estar "
            "entre 5 e 60 minutos."
        )

    return minutos


def obter_url_base():
    """Obtém o endereço público da aplicação."""

    url_base = os.getenv(
        "APP_BASE_URL",
        "",
    ).strip().rstrip("/")

    if not url_base:
        raise RuntimeError(
            "APP_BASE_URL não foi configurada."
        )

    if not (
        url_base.startswith("http://")
        or url_base.startswith("https://")
    ):
        raise RuntimeError(
            "APP_BASE_URL precisa começar com "
            "http:// ou https://."
        )

    return url_base


def validar_nova_senha(senha):
    """Valida os requisitos mínimos da nova senha."""

    if len(senha) < 8:
        return (
            "A senha precisa possuir pelo menos "
            "8 caracteres."
        )

    if len(senha) > 200:
        return (
            "A senha não pode ultrapassar "
            "200 caracteres."
        )

    if not any(
        caractere.islower()
        for caractere in senha
    ):
        return (
            "A senha precisa possuir pelo menos "
            "uma letra minúscula."
        )

    if not any(
        caractere.isupper()
        for caractere in senha
    ):
        return (
            "A senha precisa possuir pelo menos "
            "uma letra maiúscula."
        )

    if not any(
        caractere.isdigit()
        for caractere in senha
    ):
        return (
            "A senha precisa possuir pelo menos "
            "um número."
        )

    return None


# ============================================================
# CRIAÇÃO DO TOKEN
# ============================================================

def solicitar_recuperacao(email):
    """
    Cria e envia um token se o e-mail pertencer
    a um administrador ativo.

    O retorno não deve ser utilizado para revelar
    se o endereço existe ou não.
    """

    email_normalizado = email.strip().casefold()

    if not email_normalizado:
        return False

    agora = datetime.now(timezone.utc)
    validade_minutos = obter_validade_token()

    token_original = secrets.token_urlsafe(48)

    token_hash = gerar_hash_token(
        token_original
    )

    with SessaoLocal() as sessao_banco:
        administrador = sessao_banco.scalar(
            select(Administrador).where(
                func.lower(
                    Administrador.email
                ) == email_normalizado,

                Administrador.ativo.is_(True),
            )
        )

        if administrador is None:
            return False

        tokens_anteriores = sessao_banco.scalars(
            select(TokenRecuperacaoSenha).where(
                TokenRecuperacaoSenha.administrador_id
                == administrador.id,

                TokenRecuperacaoSenha.utilizado_em.is_(
                    None
                ),
            )
        ).all()

        for token_anterior in tokens_anteriores:
            token_anterior.utilizado_em = agora

        novo_token = TokenRecuperacaoSenha(
            administrador_id=administrador.id,
            token_hash=token_hash,
            expira_em=(
                agora
                + timedelta(
                    minutes=validade_minutos
                )
            ),
        )

        sessao_banco.add(novo_token)
        sessao_banco.commit()

        destinatario = administrador.email

    link_recuperacao = (
        f"{obter_url_base()}"
        f"/redefinir-senha/{token_original}"
    )

    try:
        enviar_email_recuperacao(
            destinatario=destinatario,
            link_recuperacao=link_recuperacao,
            validade_minutos=validade_minutos,
        )

    except (
        ConfiguracaoEmailErro,
        EnvioEmailErro,
    ):
        # Se o envio falhar, o token é invalidado.
        with SessaoLocal() as sessao_banco:
            token_salvo = sessao_banco.scalar(
                select(
                    TokenRecuperacaoSenha
                ).where(
                    TokenRecuperacaoSenha.token_hash
                    == token_hash
                )
            )

            if token_salvo is not None:
                token_salvo.utilizado_em = (
                    datetime.now(timezone.utc)
                )

                sessao_banco.commit()

        raise

    return True


# ============================================================
# CONSULTA E UTILIZAÇÃO DO TOKEN
# ============================================================

def token_esta_valido(token_original):
    """Informa se um token pode redefinir uma senha."""

    if not token_original:
        return False

    token_hash = gerar_hash_token(
        token_original
    )

    agora = datetime.now(timezone.utc)

    with SessaoLocal() as sessao_banco:
        token_salvo = sessao_banco.scalar(
            select(
                TokenRecuperacaoSenha
            )
            .join(
                Administrador,
                Administrador.id
                == TokenRecuperacaoSenha.administrador_id,
            )
            .where(
                TokenRecuperacaoSenha.token_hash
                == token_hash,

                TokenRecuperacaoSenha.utilizado_em.is_(
                    None
                ),

                TokenRecuperacaoSenha.expira_em
                > agora,

                Administrador.ativo.is_(True),
            )
        )

        return token_salvo is not None


def redefinir_senha_com_token(
    token_original,
    nova_senha,
):
    """
    Altera a senha e invalida todos os tokens
    pendentes do administrador.
    """

    token_hash = gerar_hash_token(
        token_original
    )

    agora = datetime.now(timezone.utc)

    with SessaoLocal() as sessao_banco:
        token_salvo = sessao_banco.scalar(
            select(
                TokenRecuperacaoSenha
            )
            .where(
                TokenRecuperacaoSenha.token_hash
                == token_hash
            )
            .with_for_update()
        )

        if token_salvo is None:
            return False

        if token_salvo.utilizado_em is not None:
            return False

        expiracao = token_salvo.expira_em

        if expiracao.tzinfo is None:
            expiracao = expiracao.replace(
                tzinfo=timezone.utc
            )

        if expiracao <= agora:
            return False

        administrador = sessao_banco.get(
            Administrador,
            token_salvo.administrador_id,
        )

        if (
            administrador is None
            or not administrador.ativo
        ):
            return False

        administrador.senha_hash = (
            generate_password_hash(
                nova_senha
            )
        )

        administrador.atualizado_em = agora

        tokens_pendentes = sessao_banco.scalars(
            select(TokenRecuperacaoSenha).where(
                TokenRecuperacaoSenha.administrador_id
                == administrador.id,

                TokenRecuperacaoSenha.utilizado_em.is_(
                    None
                ),
            )
        ).all()

        for token_pendente in tokens_pendentes:
            token_pendente.utilizado_em = agora

        sessao_banco.commit()

    return True


# ============================================================
# ROTAS DE RECUPERAÇÃO
# ============================================================

def configurar_rotas_recuperacao(
    app,
    limiter,
):
    """Registra as páginas públicas de recuperação."""

    @app.route(
        "/esqueci-senha",
        methods=["GET", "POST"],
    )
    @limiter.limit(
        "3 per 15 minutes",
        methods=["POST"],
    )
    def esqueci_senha():
        """Solicita o envio do link de recuperação."""

        mensagem = None

        if request.method == "POST":
            email = request.form.get(
                "email",
                "",
            )

            try:
                solicitar_recuperacao(email)

            except (
                SQLAlchemyError,
                ConfiguracaoEmailErro,
                EnvioEmailErro,
                RuntimeError,
            ):
                current_app.logger.exception(
                    "Não foi possível processar "
                    "a recuperação de senha."
                )

            mensagem = (
                "Se existir uma conta ativa com esse "
                "e-mail, enviaremos as instruções "
                "para redefinir a senha."
            )

        return render_template(
            "esqueci_senha.html",
            mensagem=mensagem,
        )

    @app.route(
        "/redefinir-senha/<token>",
        methods=["GET", "POST"],
    )
    @limiter.limit(
        "10 per 15 minutes",
        methods=["POST"],
    )
    def redefinir_senha(token):
        """Exibe e processa a nova senha."""

        try:
            token_valido = token_esta_valido(
                token
            )

        except SQLAlchemyError:
            current_app.logger.exception(
                "Não foi possível validar "
                "o token de recuperação."
            )

            token_valido = False

        erro = None
        senha_redefinida = False

        if (
            request.method == "POST"
            and token_valido
        ):
            nova_senha = request.form.get(
                "nova_senha",
                "",
            )

            confirmacao_senha = request.form.get(
                "confirmacao_senha",
                "",
            )

            if nova_senha != confirmacao_senha:
                erro = (
                    "A confirmação não corresponde "
                    "à nova senha."
                )

            else:
                erro = validar_nova_senha(
                    nova_senha
                )

            if erro is None:
                try:
                    senha_redefinida = (
                        redefinir_senha_com_token(
                            token,
                            nova_senha,
                        )
                    )

                except SQLAlchemyError:
                    current_app.logger.exception(
                        "Não foi possível redefinir "
                        "a senha administrativa."
                    )

                    erro = (
                        "Não foi possível alterar "
                        "a senha agora."
                    )

                if not senha_redefinida:
                    token_valido = False

        return render_template(
            "redefinir_senha.html",
            token_valido=token_valido,
            erro=erro,
            senha_redefinida=senha_redefinida,
        )