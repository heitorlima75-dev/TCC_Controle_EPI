from flask import abort

from backend.app.web import criar_app


def testar_paginas_erro():
    """
    Testa páginas e respostas de erro sem acessar
    ou alterar o banco de dados.
    """

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
        PROPAGATE_EXCEPTIONS=False,
    )

    @app.get("/teste/erro-403")
    def gerar_erro_403():
        abort(403)

    @app.get("/teste/erro-500")
    def gerar_erro_500():
        raise RuntimeError(
            "Erro criado somente para o teste."
        )

    cliente = app.test_client()

    # ========================================================
    # ERRO 403
    # ========================================================

    resposta = cliente.get(
        "/teste/erro-403"
    )

    pagina = resposta.get_data(
        as_text=True
    )

    assert resposta.status_code == 403
    assert "Acesso não permitido" in pagina
    assert "Voltar ao sistema" in pagina
    assert "RuntimeError" not in pagina

    # ========================================================
    # ERRO 404
    # ========================================================

    resposta = cliente.get(
        "/pagina-que-nao-existe"
    )

    pagina = resposta.get_data(
        as_text=True
    )

    assert resposta.status_code == 404
    assert "Página não encontrada" in pagina
    assert "Voltar ao sistema" in pagina

    # ========================================================
    # ERRO 500
    # ========================================================

    resposta = cliente.get(
        "/teste/erro-500"
    )

    pagina = resposta.get_data(
        as_text=True
    )

    assert resposta.status_code == 500
    assert "Erro interno do sistema" in pagina
    assert "RuntimeError" not in pagina
    assert "Erro criado somente para o teste" not in pagina

    # ========================================================
    # ERRO DE API EM JSON
    # ========================================================

    resposta = cliente.get(
        "/api/rota-que-nao-existe"
    )

    dados = resposta.get_json()

    assert resposta.status_code == 404
    assert dados["status"] == "NAO_ENCONTRADO"
    assert "mensagem" in dados

    print("\nTESTE APROVADO")
    print("Página de erro 403 funcionando.")
    print("Página de erro 404 funcionando.")
    print("Página de erro 500 funcionando.")
    print("Detalhes técnicos não foram exibidos.")
    print("Erros das APIs continuam retornando JSON.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_paginas_erro()