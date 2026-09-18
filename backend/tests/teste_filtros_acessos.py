from datetime import datetime
from unittest.mock import patch

from backend.app.web import criar_app


REGISTRO_EXEMPLO = {
    "id": 20,
    "colaborador_id": 6,
    "nome_colaborador": "Ricardo",
    "matricula_colaborador": "COL-000006",
    "cartao_id": 6,
    "codigo_qr_lido": "EPI-QR-TESTE",
    "qr_valido": True,
    "capacete_detectado": True,
    "oculos_detectado": True,
    "confianca_capacete": None,
    "confianca_oculos": None,
    "resultado": "LIBERADO",
    "motivo": (
        "Todos os EPIs obrigatórios "
        "foram detectados."
    ),
    "data_hora": datetime(
        2026,
        9,
        15,
        10,
        30,
        0,
    ),
}


PAGINACAO_EXEMPLO = {
    "registros": [
        REGISTRO_EXEMPLO,
    ],
    "total": 25,
    "pagina": 2,
    "por_pagina": 10,
    "total_paginas": 3,
    "paginas": [
        1,
        2,
        3,
    ],
}


def testar_filtros_acessos():
    """
    Testa pesquisa, filtros e paginação sem consultar
    ou alterar o banco de dados real.
    """

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
    )

    cliente = app.test_client()

    # ========================================================
    # PESQUISA, FILTROS E PAGINAÇÃO
    # ========================================================

    with patch(
        (
            "backend.app.web."
            "listar_registros_acesso_paginado"
        ),
        return_value=PAGINACAO_EXEMPLO,
    ) as consultar_mock:
        resposta = cliente.get(
            "/acessos",
            query_string={
                "pesquisa": "Ricardo",
                "resultado": "LIBERADO",
                "data_inicial": "2026-09-01",
                "data_final": "2026-09-30",
                "pagina": "2",
            },
        )

    pagina = resposta.get_data(
        as_text=True
    )

    pagina_normalizada = " ".join(
        pagina.split()
    )

    assert resposta.status_code == 200
    assert "Ricardo" in pagina_normalizada
    assert "COL-000006" in pagina_normalizada
    assert "LIBERADO" in pagina_normalizada
    assert "25 registros" in pagina_normalizada
    assert "Página 2 de 3" in pagina_normalizada
    assert "Anterior" in pagina_normalizada
    assert "Próxima" in pagina_normalizada

    assert 'value="Ricardo"' in pagina
    assert 'value="LIBERADO"' in pagina
    assert "selected" in pagina

    consultar_mock.assert_called_once_with(
        pesquisa="Ricardo",
        resultado="LIBERADO",
        data_inicial="2026-09-01",
        data_final="2026-09-30",
        pagina="2",
        por_pagina=10,
    )

    # ========================================================
    # ERRO DE VALIDAÇÃO DOS FILTROS
    # ========================================================

    with patch(
        (
            "backend.app.web."
            "listar_registros_acesso_paginado"
        ),
        side_effect=ValueError(
            "A data inicial não pode ser posterior "
            "à data final."
        ),
    ):
        resposta = cliente.get(
            "/acessos",
            query_string={
                "data_inicial": "2026-09-30",
                "data_final": "2026-09-01",
            },
        )

    pagina = resposta.get_data(
        as_text=True
    )

    assert resposta.status_code == 200

    assert (
        "A data inicial não pode ser posterior "
        "à data final."
    ) in pagina

    print("\nTESTE APROVADO")
    print("Pesquisa por colaborador funcionando.")
    print("Filtro por resultado funcionando.")
    print("Filtros de data funcionando.")
    print("Paginação funcionando.")
    print("Filtros foram mantidos ao navegar.")
    print("Datas inválidas foram tratadas.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_filtros_acessos()