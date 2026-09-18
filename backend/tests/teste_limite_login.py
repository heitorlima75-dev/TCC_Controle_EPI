import os
import re
from unittest.mock import patch

from werkzeug.security import generate_password_hash

from backend.app.web import criar_app


USUARIO_TESTE = "admin_teste"
SENHA_TESTE = "SenhaSeguraTeste123"

IP_TESTE = "198.51.100.10"
OUTRO_IP_TESTE = "198.51.100.11"


def obter_token_csrf(cliente):
    """Obtém o token CSRF da página de login."""

    resposta = cliente.get("/login")

    assert resposta.status_code == 200

    pagina = resposta.get_data(
        as_text=True,
    )

    resultado = re.search(
        (
            r'name=["\']csrf_token["\']'
            r'[^>]*value=["\']([^"\']+)["\']'
        ),
        pagina,
    )

    if resultado is None:
        raise AssertionError(
            "Token CSRF não encontrado no formulário."
        )

    return resultado.group(1)


def enviar_login(
    cliente,
    usuario,
    senha,
    endereco_ip,
):
    """Envia o formulário de login com CSRF válido."""

    token_csrf = obter_token_csrf(
        cliente
    )

    return cliente.post(
        "/login",
        data={
            "usuario": usuario,
            "senha": senha,
            "csrf_token": token_csrf,
        },
        environ_overrides={
            "REMOTE_ADDR": endereco_ip,
        },
    )


def testar_limite_login():
    """
    Testa o bloqueio temporário de tentativas incorretas.

    Nenhum servidor, banco ou usuário real é alterado.
    """

    variaveis_teste = {
        "SECRET_KEY": (
            "chave-secreta-utilizada-apenas-"
            "no-teste-de-limite-login-123456"
        ),
        "ADMIN_USERNAME": USUARIO_TESTE,
        "ADMIN_PASSWORD_HASH": (
            generate_password_hash(
                SENHA_TESTE
            )
        ),
        "SESSION_COOKIE_SECURE": "false",
        "API_KEY": (
            "chave-api-utilizada-apenas-"
            "nos-testes-123456789"
        ),
    }

    with patch.dict(
        os.environ,
        variaveis_teste,
        clear=False,
    ):
        app = criar_app()

    app.config["TESTING"] = True

    cliente = app.test_client()

    # ========================================================
    # CINCO TENTATIVAS INCORRETAS
    # ========================================================

    for numero_tentativa in range(1, 6):
        resposta = enviar_login(
            cliente=cliente,
            usuario=USUARIO_TESTE,
            senha="senha-incorreta",
            endereco_ip=IP_TESTE,
        )

        assert resposta.status_code == 401
        assert (
            b"Usu\xc3\xa1rio ou senha incorretos"
            in resposta.data
        )

        print(
            f"Tentativa incorreta "
            f"{numero_tentativa}/5 recusada."
        )

    # ========================================================
    # SEXTA TENTATIVA BLOQUEADA
    # ========================================================

    resposta = enviar_login(
        cliente=cliente,
        usuario=USUARIO_TESTE,
        senha="senha-incorreta",
        endereco_ip=IP_TESTE,
    )

    assert resposta.status_code == 429
    assert (
        b"Muitas tentativas incorretas"
        in resposta.data
    )

    # ========================================================
    # SENHA CORRETA TAMBÉM FICA BLOQUEADA NO MESMO IP
    # ========================================================

    resposta = enviar_login(
        cliente=cliente,
        usuario=USUARIO_TESTE,
        senha=SENHA_TESTE,
        endereco_ip=IP_TESTE,
    )

    assert resposta.status_code == 429

    # ========================================================
    # OUTRO ENDEREÇO NÃO FICA BLOQUEADO
    # ========================================================

    outro_cliente = app.test_client()

    resposta = enviar_login(
        cliente=outro_cliente,
        usuario=USUARIO_TESTE,
        senha=SENHA_TESTE,
        endereco_ip=OUTRO_IP_TESTE,
    )

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/")

    print("\nTESTE APROVADO")
    print("Cinco tentativas incorretas foram recusadas.")
    print("A sexta tentativa retornou HTTP 429.")
    print("O endereço foi bloqueado temporariamente.")
    print("Outro endereço conseguiu autenticar normalmente.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_limite_login()