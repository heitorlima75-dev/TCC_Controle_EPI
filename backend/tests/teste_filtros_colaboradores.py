from unittest.mock import patch

from backend.app.web import criar_app


COLABORADOR_EXEMPLO = {
    "id": 6,
    "nome": "Ricardo",
    "matricula": "COL-000006",
    "setor": "Produção",
    "funcao": "Operador",
    "ativo": True,
    "criado_em": None,
    "cartao_id": 6,
    "codigo_qr": "EPI-QR-RICARDO",
    "status_cartao": "VALIDO",
    "cartao_criado_em": None,
    "invalidado_em": None,
    "motivo_invalidacao": None,
}


def normalizar_html(resposta):
    """Remove espaços excedentes para facilitar as verificações."""

    return " ".join(
        resposta.get_data(
            as_text=True,
        ).split()
    )


def testar_pesquisa_por_colaborador():
    """
    Testa a pesquisa por nome ou matrícula sem acessar
    o banco de dados real.
    """

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
    )

    cliente = app.test_client()

    with patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[COLABORADOR_EXEMPLO],
    ) as listar_mock:

        resposta = cliente.get(
            "/colaboradores",
            query_string={
                "pesquisa": "Ricardo",
                "status": "",
            },
        )

    pagina = normalizar_html(resposta)

    assert resposta.status_code == 200
    assert "Ricardo" in pagina
    assert "COL-000006" in pagina
    assert 'value="Ricardo"' in pagina

    listar_mock.assert_called_once_with(
        pesquisa="Ricardo",
        status="",
    )

    print("Pesquisa por nome ou matrícula funcionando.")


def testar_filtro_por_status():
    """Testa o filtro de colaboradores ativos."""

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
    )

    cliente = app.test_client()

    with patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[COLABORADOR_EXEMPLO],
    ) as listar_mock:

        resposta = cliente.get(
            "/colaboradores",
            query_string={
                "pesquisa": "",
                "status": "ATIVO",
            },
        )

    pagina = normalizar_html(resposta)

    assert resposta.status_code == 200
    assert "Ricardo" in pagina
    assert 'value="ATIVO" selected' in pagina

    listar_mock.assert_called_once_with(
        pesquisa="",
        status="ATIVO",
    )

    print("Filtro por status funcionando.")


def testar_filtros_combinados():
    """Testa pesquisa e status utilizados ao mesmo tempo."""

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
    )

    cliente = app.test_client()

    with patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[COLABORADOR_EXEMPLO],
    ) as listar_mock:

        resposta = cliente.get(
            "/colaboradores",
            query_string={
                "pesquisa": "COL-000006",
                "status": "ativo",
            },
        )

    pagina = normalizar_html(resposta)

    assert resposta.status_code == 200
    assert "COL-000006" in pagina
    assert 'value="COL-000006"' in pagina
    assert 'value="ATIVO" selected' in pagina

    listar_mock.assert_called_once_with(
        pesquisa="COL-000006",
        status="ATIVO",
    )

    print("Pesquisa e status combinados funcionando.")


def testar_status_invalido():
    """Confirma que um status inválido é tratado pela página."""

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
    )

    cliente = app.test_client()

    with patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        side_effect=ValueError(
            "O status informado é inválido."
        ),
    ):

        resposta = cliente.get(
            "/colaboradores",
            query_string={
                "status": "DESCONHECIDO",
            },
        )

    pagina = normalizar_html(resposta)

    assert resposta.status_code == 200
    assert "O status informado é inválido." in pagina

    print("Status inválido tratado corretamente.")


def testar_confirmacoes_externas():
    """
    Confirma que as ações usam atributos interpretados pelo
    JavaScript externo, sem JavaScript inline bloqueado pela CSP.
    """

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
    )

    cliente = app.test_client()

    with patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[COLABORADOR_EXEMPLO],
    ):

        resposta = cliente.get(
            "/colaboradores"
        )

    pagina = resposta.get_data(
        as_text=True,
    )

    assert resposta.status_code == 200
    assert "data-confirmacao" in pagina
    assert "onsubmit=" not in pagina

    print("Confirmações externas funcionando.")


def testar_filtros_colaboradores():
    """Executa todos os testes dos filtros."""

    testar_pesquisa_por_colaborador()
    testar_filtro_por_status()
    testar_filtros_combinados()
    testar_status_invalido()
    testar_confirmacoes_externas()

    print("\nTESTE APROVADO")
    print("Pesquisa por colaborador funcionando.")
    print("Filtro por status funcionando.")
    print("Filtros combinados funcionando.")
    print("Valores dos filtros foram mantidos.")
    print("Status inválido foi tratado.")
    print("Confirmações são executadas pelo JavaScript externo.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_filtros_colaboradores()