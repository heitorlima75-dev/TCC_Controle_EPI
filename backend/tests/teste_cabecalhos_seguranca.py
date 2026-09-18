from backend.app.web import criar_app


def verificar_cabecalhos(resposta):
    """Confirma a presença dos cabeçalhos de segurança."""

    assert resposta.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert resposta.headers[
        "X-Frame-Options"
    ] == "DENY"

    assert resposta.headers[
        "Referrer-Policy"
    ] == "same-origin"

    assert "camera=()" in resposta.headers[
        "Permissions-Policy"
    ]

    politica_conteudo = resposta.headers[
        "Content-Security-Policy"
    ]

    assert "default-src 'self'" in politica_conteudo
    assert "frame-ancestors 'none'" in politica_conteudo
    assert "object-src 'none'" in politica_conteudo

    assert "max-age=31536000" in resposta.headers[
        "Strict-Transport-Security"
    ]

    controle_cache = resposta.headers[
        "Cache-Control"
    ]

    assert "no-store" in controle_cache
    assert "no-cache" in controle_cache

    assert resposta.headers[
        "Pragma"
    ] == "no-cache"

    assert resposta.headers[
        "Expires"
    ] == "0"


def testar_cabecalhos_seguranca():
    """
    Testa os cabeçalhos sem alterar banco ou dados reais.
    """

    app = criar_app()
    app.config["TESTING"] = True

    cliente = app.test_client()

    resposta_login = cliente.get(
        "/login"
    )

    assert resposta_login.status_code == 200

    verificar_cabecalhos(
        resposta_login
    )

    resposta_api = cliente.get(
        "/api/status"
    )

    assert resposta_api.status_code == 200

    verificar_cabecalhos(
        resposta_api
    )

    print("\nTESTE APROVADO")
    print("Proteção contra MIME sniffing configurada.")
    print("Exibição do sistema em frames bloqueada.")
    print("Política de conteúdo configurada.")
    print("Permissões desnecessárias bloqueadas.")
    print("Cache de informações privadas desativado.")
    print("HSTS configurado para o Render.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_cabecalhos_seguranca()