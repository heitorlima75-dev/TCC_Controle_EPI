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
from werkzeug.security import check_password_hash


csrf = CSRFProtect()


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


def interpretar_booleano(valor):
    """Converte uma variável de ambiente em booleano."""

    return str(valor).strip().lower() in {
        "1",
        "true",
        "sim",
        "yes",
        "on",
    }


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

    if len(chave_sessao) < 32:
        raise RuntimeError(
            "SECRET_KEY não foi configurada corretamente."
        )

    if not usuario_admin or not hash_senha:
        raise RuntimeError(
            "As credenciais administrativas "
            "não foram configuradas."
        )

    app.config.update(
        SECRET_KEY=chave_sessao,
        ADMIN_USERNAME=usuario_admin,
        ADMIN_PASSWORD_HASH=hash_senha,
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

    @app.errorhandler(429)
    def muitas_tentativas_login(_erro):
        """Informa o bloqueio temporário do login."""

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

        Somente respostas de senha incorreta, HTTP 401,
        são contabilizadas no limite.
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

            usuario_esperado = current_app.config[
                "ADMIN_USERNAME"
            ]

            hash_esperado = current_app.config[
                "ADMIN_PASSWORD_HASH"
            ]

            usuario_valido = hmac.compare_digest(
                usuario_informado,
                usuario_esperado,
            )

            try:
                senha_valida = check_password_hash(
                    hash_esperado,
                    senha_informada,
                )

            except (TypeError, ValueError):
                senha_valida = False

            if usuario_valido and senha_valida:
                session.clear()
                session.permanent = True

                session[
                    "administrador_autenticado"
                ] = True

                session[
                    "administrador_usuario"
                ] = usuario_esperado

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