import re
from unittest.mock import patch

from werkzeug.security import generate_password_hash

from backend.app.web import criar_app


USUARIO_TESTE = "admin_teste"
SENHA_TESTE = "SenhaSeguraTeste123!"
ID_ADMINISTRADOR_TESTE = 999


def extrair_token_csrf(resposta):
    """Extrai o token CSRF do formulário HTML."""

    resultado = re.search(
        rb'name="csrf_token"\s+value="([^"]+)"',
        resposta.data,
    )

    if resultado is None:
        raise AssertionError(
            "Token CSRF não encontrado na página."
        )

    return resultado.group(1).decode("utf-8")


@patch(
    "backend.app.autenticacao.buscar_administrador_banco"
)
def testar_login(
    buscar_administrador_mock,
):
    """Testa login, sessão, proteção de rotas e logout."""

    senha_hash_teste = generate_password_hash(
        SENHA_TESTE
    )

    buscar_administrador_mock.return_value = (
        {
            "id": ID_ADMINISTRADOR_TESTE,
            "usuario": USUARIO_TESTE,
            "email": "admin.teste@example.com",
            "senha_hash": senha_hash_teste,
            "ativo": True,
        },
        True,
    )

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=False,
        WTF_CSRF_ENABLED=True,
        SESSION_COOKIE_SECURE=False,
        SECRET_KEY=(
            "chave-secreta-utilizada-somente-"
            "durante-os-testes-de-login"
        ),
        AUTH_FALLBACK_ENV=False,
    )

    cliente = app.test_client()

    # ========================================================
    # ACESSO SEM LOGIN
    # ========================================================

    resposta = cliente.get("/")

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(
        "/login"
    )

    resposta = cliente.get("/colaboradores")

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(
        "/login"
    )

    # ========================================================
    # PÁGINA DE LOGIN
    # ========================================================

    resposta_login = cliente.get("/login")

    assert resposta_login.status_code == 200
    assert b"Acesso administrativo" in resposta_login.data
    assert b'csrf_token' in resposta_login.data

    token_csrf = extrair_token_csrf(
        resposta_login
    )

    # ========================================================
    # LOGIN SEM CSRF
    # ========================================================

    resposta = cliente.post(
        "/login",
        data={
            "usuario": USUARIO_TESTE,
            "senha": SENHA_TESTE,
        },
    )

    assert resposta.status_code == 400

    # ========================================================
    # SENHA INCORRETA
    # ========================================================

    resposta = cliente.post(
        "/login",
        data={
            "csrf_token": token_csrf,
            "usuario": USUARIO_TESTE,
            "senha": "senha-incorreta",
        },
    )

    assert resposta.status_code == 401
    assert (
        b"Usu\xc3\xa1rio ou senha incorretos"
        in resposta.data
    )

    # ========================================================
    # LOGIN CORRETO
    # ========================================================

    resposta = cliente.post(
        "/login",
        data={
            "csrf_token": token_csrf,
            "usuario": USUARIO_TESTE,
            "senha": SENHA_TESTE,
        },
        follow_redirects=False,
    )

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/")

    with cliente.session_transaction() as sessao:
        assert (
            sessao["administrador_autenticado"]
            is True
        )

        assert (
            sessao["administrador_usuario"]
            == USUARIO_TESTE
        )

        assert (
            sessao["administrador_id"]
            == ID_ADMINISTRADOR_TESTE
        )

        assert (
            sessao["autenticacao_origem"]
            == "banco"
        )

    # ========================================================
    # DASHBOARD AUTENTICADO
    # ========================================================

    with patch(
        "backend.app.web.obter_resumo_dashboard",
        return_value={
            "total_colaboradores": 0,
            "acessos_liberados": 0,
            "acessos_negados": 0,
        },
    ), patch(
        "backend.app.web.listar_registros_acesso",
        return_value=[],
    ):
        resposta = cliente.get("/")

        assert resposta.status_code == 200

    assert b"Dashboard" in resposta.data
    assert USUARIO_TESTE.encode() in resposta.data

    token_logout = extrair_token_csrf(
        resposta
    )

    # ========================================================
    # LOGOUT
    # ========================================================

    resposta = cliente.post(
        "/logout",
        data={
            "csrf_token": token_logout,
        },
        follow_redirects=False,
    )

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(
        "/login"
    )

    with cliente.session_transaction() as sessao:
        assert (
            "administrador_autenticado"
            not in sessao
        )

        assert (
            "administrador_id"
            not in sessao
        )

    # ========================================================
    # ACESSO DEPOIS DO LOGOUT
    # ========================================================

    resposta = cliente.get("/")

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(
        "/login"
    )

    assert buscar_administrador_mock.called

    print("\nTESTE APROVADO")
    print("Rotas administrativas protegidas.")
    print("Página de login funcionando.")
    print("Requisição sem CSRF recusada.")
    print("Senha incorreta recusada.")
    print("Login pelo banco criou a sessão.")
    print("ID do administrador salvo na sessão.")
    print("Dashboard liberado após autenticação.")
    print("Logout encerrou a sessão.")
    print("Acesso após logout foi bloqueado.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_login()