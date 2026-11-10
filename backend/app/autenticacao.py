import hmac
import os
from datetime import timedelta
from functools import wraps

from flask import (
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash

from backend.app.modelos import Administrador
from backend.app.orm import SessaoLocal
from backend.app.recuperacao_senha import (
    configurar_rotas_recuperacao,
)


csrf = CSRFProtect()


# ============================================================
# LIMITE DE TENTATIVAS
# ============================================================

def identificar_tentativa_login():
    """
    Cria uma identificação para limitar tentativas.

    O limite considera o endereço do cliente e o nome
    de usuário informado.
    """

    endereco_cliente = get_remote_address()

    usuario_informado = request.form.get(
        "usuario",
        "",
    ).strip().casefold()

    if not usuario_informado:
        usuario_informado = "sem_usuario"

    return (
        f"{endereco_cliente}:"
        f"{usuario_informado}"
    )


limiter = Limiter(
    key_func=identificar_tentativa_login,
    default_limits=[],
    storage_uri="memory://",
)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def interpretar_booleano(valor):
    """Converte uma variável de ambiente em booleano."""

    return str(valor).strip().lower() in {
        "1",
        "true",
        "sim",
        "yes",
        "on",
    }


def verificar_senha(
    senha_hash,
    senha_informada,
):
    """Compara uma senha com um hash de forma segura."""

    if not senha_hash:
        return False

    try:
        return check_password_hash(
            senha_hash,
            senha_informada,
        )

    except (TypeError, ValueError):
        return False


def buscar_administrador_banco(usuario):
    """
    Procura um administrador no banco.

    Retorna uma tupla formada por:
    - dados do administrador ou None;
    - indicador de que a consulta ao banco funcionou.
    """

    if not usuario:
        return None, True

    try:
        with SessaoLocal() as sessao_banco:
            administrador = sessao_banco.scalar(
                select(Administrador).where(
                    func.lower(
                        Administrador.usuario
                    ) == usuario.lower()
                )
            )

            if administrador is None:
                return None, True

            dados_administrador = {
                "id": administrador.id,
                "usuario": administrador.usuario,
                "email": administrador.email,
                "senha_hash": administrador.senha_hash,
                "ativo": administrador.ativo,
            }

            return dados_administrador, True

    except SQLAlchemyError:
        current_app.logger.exception(
            "Não foi possível consultar "
            "o administrador no banco."
        )

        return None, False


def validar_credenciais_ambiente(
    usuario_informado,
    senha_informada,
):
    """
    Valida as credenciais antigas do ambiente.

    Esse método existe temporariamente como contingência
    para indisponibilidade do banco.
    """

    if not current_app.config.get(
        "AUTH_FALLBACK_ENV",
        False,
    ):
        return None

    usuario_esperado = current_app.config.get(
        "ADMIN_USERNAME",
        "",
    )

    hash_esperado = current_app.config.get(
        "ADMIN_PASSWORD_HASH",
        "",
    )

    usuario_valido = hmac.compare_digest(
        usuario_informado,
        usuario_esperado,
    )

    senha_valida = verificar_senha(
        hash_esperado,
        senha_informada,
    )

    if not (
        usuario_valido
        and senha_valida
    ):
        return None

    return {
        "id": None,
        "usuario": usuario_esperado,
        "origem": "ambiente",
    }


def criar_sessao_administrativa(
    administrador,
):
    """Cria a sessão autenticada do administrador."""

    session.clear()
    session.permanent = True

    session[
        "administrador_autenticado"
    ] = True

    session[
        "administrador_usuario"
    ] = administrador["usuario"]

    administrador_id = administrador.get(
        "id"
    )

    if administrador_id is not None:
        session[
            "administrador_id"
        ] = administrador_id

    session[
        "autenticacao_origem"
    ] = administrador.get(
        "origem",
        "banco",
    )


# ============================================================
# CONFIGURAÇÃO DA AUTENTICAÇÃO
# ============================================================

def configurar_autenticacao(app):
    """Configura login, sessão, CSRF e limite de tentativas."""

    chave_sessao = os.getenv(
        "SECRET_KEY",
        "",
    ).strip()

    usuario_admin = os.getenv(
        "ADMIN_USERNAME",
        "",
    ).strip()

    hash_senha = os.getenv(
        "ADMIN_PASSWORD_HASH",
        "",
    ).strip()

    fallback_ambiente = interpretar_booleano(
        os.getenv(
            "AUTH_FALLBACK_ENV",
            "true",
        )
    )

    if len(chave_sessao) < 32:
        raise RuntimeError(
            "SECRET_KEY não foi configurada corretamente."
        )

    if fallback_ambiente and (
        not usuario_admin
        or not hash_senha
    ):
        raise RuntimeError(
            "As credenciais administrativas de contingência "
            "não foram configuradas."
        )

    app.config.update(
        SECRET_KEY=chave_sessao,
        ADMIN_USERNAME=usuario_admin,
        ADMIN_PASSWORD_HASH=hash_senha,
        AUTH_FALLBACK_ENV=fallback_ambiente,
        SESSION_COOKIE_NAME="controle_epi_sessao",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=interpretar_booleano(
            os.getenv(
                "SESSION_COOKIE_SECURE",
                "false",
            )
        ),
        PERMANENT_SESSION_LIFETIME=timedelta(
            hours=8
        ),
        WTF_CSRF_TIME_LIMIT=8 * 60 * 60,
        LOGIN_DISABLED=False,
        RATELIMIT_HEADERS_ENABLED=True,
    )

    limiter.init_app(app)

    rotas_publicas = {
        "static",
        "login",
        "esqueci_senha",
        "redefinir_senha",
        "healthz",
        "api_status",
        "api_validar_qrcode",
        "api_registrar_acesso",
    }

    @app.before_request
    def proteger_paginas_administrativas():
        """Exige login nas páginas administrativas."""

        if current_app.config.get(
            "LOGIN_DISABLED",
            False,
        ):
            return None

        if request.endpoint is None:
            return None

        if request.endpoint in rotas_publicas:
            return None

        if not session.get(
            "administrador_autenticado",
            False,
        ):
            return redirect(
                url_for("login")
            )

        return None

    # O verificador de login foi registrado primeiro.
    # Assim, uma pessoa sem sessão é enviada ao login
    # antes da validação CSRF das páginas administrativas.
    csrf.init_app(app)

    configurar_rotas_recuperacao(
        app,
        limiter,
    )

    @app.errorhandler(429)
    def muitas_tentativas(_erro):
        """Informa o bloqueio temporário da operação."""

        if request.endpoint == "esqueci_senha":
            return render_template(
                "esqueci_senha.html",
                mensagem=None,
                erro=(
                    "Muitas solicitações de recuperação. "
                    "Aguarde 15 minutos e tente novamente."
                ),
            ), 429

        if request.endpoint == "redefinir_senha":
            return render_template(
                "redefinir_senha.html",
                token_valido=False,
                senha_redefinida=False,
                limite_excedido=True,
                erro=(
                    "Muitas tentativas. Aguarde 15 minutos "
                    "e solicite um novo link."
                ),
            ), 429

        usuario_informado = request.form.get(
            "usuario",
            "",
        ).strip()

        return render_template(
            "login.html",
            erro=(
                "Muitas tentativas incorretas. "
                "Aguarde 15 minutos e tente novamente."
            ),
            usuario_informado=usuario_informado,
        ), 429

    @app.route(
        "/login",
        methods=["GET", "POST"],
    )
    @limiter.limit(
        "5 per 15 minutes",
        methods=["POST"],
        deduct_when=lambda resposta: (
            resposta.status_code == 401
        ),
    )
    def login():
        """
        Autentica o administrador do sistema.

        O banco é consultado primeiro. O ambiente somente
        é utilizado se a consulta ao banco falhar.
        """

        if session.get(
            "administrador_autenticado",
            False,
        ):
            return redirect(
                url_for("dashboard")
            )

        erro = None
        status_http = 200
        usuario_informado = ""

        if request.method == "POST":
            usuario_informado = request.form.get(
                "usuario",
                "",
            ).strip()

            senha_informada = request.form.get(
                "senha",
                "",
            )

            administrador, banco_disponivel = (
                buscar_administrador_banco(
                    usuario_informado
                )
            )

            administrador_autenticado = None

            if banco_disponivel:
                if (
                    administrador is not None
                    and administrador["ativo"]
                    and verificar_senha(
                        administrador["senha_hash"],
                        senha_informada,
                    )
                ):
                    administrador_autenticado = {
                        "id": administrador["id"],
                        "usuario": administrador["usuario"],
                        "origem": "banco",
                    }

            else:
                administrador_autenticado = (
                    validar_credenciais_ambiente(
                        usuario_informado,
                        senha_informada,
                    )
                )

            if administrador_autenticado is not None:
                criar_sessao_administrativa(
                    administrador_autenticado
                )

                return redirect(
                    url_for("dashboard")
                )

            erro = "Usuário ou senha incorretos."
            status_http = 401

        return render_template(
            "login.html",
            erro=erro,
            usuario_informado=usuario_informado,
        ), status_http

    @app.post("/logout")
    def logout():
        """Encerra a sessão administrativa."""

        session.clear()

        return redirect(
            url_for("login")
        )


def login_obrigatorio(funcao):
    """
    Decorador opcional para rotas específicas.

    A proteção principal já é executada pelo before_request.
    """

    @wraps(funcao)
    def rota_protegida(*args, **kwargs):
        if not session.get(
            "administrador_autenticado",
            False,
        ):
            return redirect(
                url_for("login")
            )

        return funcao(*args, **kwargs)

    return rota_protegida