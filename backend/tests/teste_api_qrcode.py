from unittest.mock import patch

from backend.app.web import criar_app


CHAVE_API_TESTE = (
    "chave-api-segura-utilizada-apenas-nos-testes-123456"
)

CABECALHO_AUTORIZADO = {
    "Authorization": f"Bearer {CHAVE_API_TESTE}",
}

CARTAO_VALIDO = {
    "cartao_id": 10,
    "codigo_qr": "EPI-QR-TESTE-API",
    "status_cartao": "VALIDO",
    "colaborador_id": 20,
    "nome": "Colaborador Teste API",
    "matricula": "COL-000020",
    "setor": "Automação",
    "funcao": "Técnico",
    "colaborador_ativo": True,
}


def testar_api_qrcode():
    """
    Testa a API sem cadastrar, remover
    ou alterar dados reais.
    """

    app = criar_app()

    app.config["TESTING"] = True
    app.config["API_KEY"] = CHAVE_API_TESTE

    cliente = app.test_client()

    # ========================================================
    # REQUISIÇÃO SEM CREDENCIAL
    # ========================================================

    resposta = cliente.post(
        "/api/validar-qrcode",
        json={
            "codigo_qr": "EPI-QR-TESTE",
        },
    )

    dados = resposta.get_json()

    assert resposta.status_code == 401
    assert dados["status"] == "NAO_AUTORIZADO"
    assert resposta.headers["WWW-Authenticate"] == "Bearer"

    # ========================================================
    # CREDENCIAL INCORRETA
    # ========================================================

    resposta = cliente.post(
        "/api/validar-qrcode",
        json={
            "codigo_qr": "EPI-QR-TESTE",
        },
        headers={
            "Authorization": "Bearer chave-incorreta",
        },
    )

    dados = resposta.get_json()

    assert resposta.status_code == 401
    assert dados["status"] == "NAO_AUTORIZADO"

    # ========================================================
    # REQUISIÇÃO SEM JSON
    # ========================================================

    resposta = cliente.post(
        "/api/validar-qrcode",
        headers=CABECALHO_AUTORIZADO,
    )

    dados = resposta.get_json()

    assert resposta.status_code == 400
    assert dados["status"] == "REQUISICAO_INVALIDA"

    # ========================================================
    # CÓDIGO VAZIO
    # ========================================================

    resposta = cliente.post(
        "/api/validar-qrcode",
        json={
            "codigo_qr": "",
        },
        headers=CABECALHO_AUTORIZADO,
    )

    dados = resposta.get_json()

    assert resposta.status_code == 400
    assert dados["status"] == "CODIGO_QR_OBRIGATORIO"

    # ========================================================
    # QR NÃO CADASTRADO
    # ========================================================

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=None,
    ):
        resposta = cliente.post(
            "/api/validar-qrcode",
            json={
                "codigo_qr": "QR-DESCONHECIDO",
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()

    assert resposta.status_code == 404
    assert dados["status"] == "NAO_CADASTRADO"
    assert dados["qr_valido"] is False

    # ========================================================
    # CARTÃO CANCELADO
    # ========================================================

    cartao_cancelado = dict(CARTAO_VALIDO)
    cartao_cancelado["status_cartao"] = "CANCELADO"

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=cartao_cancelado,
    ):
        resposta = cliente.post(
            "/api/validar-qrcode",
            json={
                "codigo_qr": "EPI-QR-CANCELADO",
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()

    assert resposta.status_code == 403
    assert dados["status"] == "CARTAO_CANCELADO"
    assert dados["qr_valido"] is False

    # ========================================================
    # COLABORADOR INATIVO
    # ========================================================

    colaborador_inativo = dict(CARTAO_VALIDO)
    colaborador_inativo["colaborador_ativo"] = False

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=colaborador_inativo,
    ):
        resposta = cliente.post(
            "/api/validar-qrcode",
            json={
                "codigo_qr": "EPI-QR-INATIVO",
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()

    assert resposta.status_code == 403
    assert dados["status"] == "COLABORADOR_INATIVO"
    assert dados["qr_valido"] is False

    # ========================================================
    # QR VÁLIDO
    # ========================================================

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=CARTAO_VALIDO,
    ):
        resposta = cliente.post(
            "/api/validar-qrcode",
            json={
                "codigo_qr": "EPI-QR-TESTE-API",
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()

    assert resposta.status_code == 200
    assert dados["status"] == "IDENTIFICADO"
    assert dados["qr_valido"] is True

    assert dados["colaborador"]["id"] == 20
    assert dados["colaborador"]["nome"] == (
        "Colaborador Teste API"
    )
    assert dados["colaborador"]["matricula"] == (
        "COL-000020"
    )

    assert dados["cartao"]["id"] == 10
    assert dados["cartao"]["status"] == "VALIDO"

    print("\nTESTE APROVADO")
    print("Requisição sem credencial recusada corretamente.")
    print("Credencial incorreta recusada corretamente.")
    print("Requisição sem JSON tratada corretamente.")
    print("Código QR vazio tratado corretamente.")
    print("QR não cadastrado tratado corretamente.")
    print("Cartão cancelado recusado corretamente.")
    print("Colaborador inativo recusado corretamente.")
    print("QR válido identificou o colaborador.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_api_qrcode()