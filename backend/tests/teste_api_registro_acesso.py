from datetime import datetime, timezone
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
    "codigo_qr": "EPI-QR-REGISTRO",
    "status_cartao": "VALIDO",
    "colaborador_id": 20,
    "nome": "Colaborador Teste",
    "matricula": "COL-000020",
    "setor": "Automação",
    "funcao": "Técnico",
    "colaborador_ativo": True,
}


def criar_registro_simulado(
    resultado,
    qr_valido,
    colaborador_id=None,
    cartao_id=None,
    capacete_detectado=False,
    oculos_detectado=False,
):
    """Cria o retorno simulado da função registrar_acesso."""

    return {
        "id": 100,
        "colaborador_id": colaborador_id,
        "cartao_id": cartao_id,
        "codigo_qr_lido": "EPI-QR-REGISTRO",
        "qr_valido": qr_valido,
        "capacete_detectado": capacete_detectado,
        "oculos_detectado": oculos_detectado,
        "confianca_capacete": None,
        "confianca_oculos": None,
        "resultado": resultado,
        "motivo": "Resultado simulado.",
        "data_hora": datetime(
            2026,
            9,
            14,
            12,
            0,
            0,
            tzinfo=timezone.utc,
        ),
    }


def testar_api_registro_acesso():
    """
    Testa o registro de acesso sem alterar
    dados reais do banco.
    """

    app = criar_app()

    app.config["TESTING"] = True
    app.config["API_KEY"] = CHAVE_API_TESTE

    cliente = app.test_client()

    # ========================================================
    # REQUISIÇÃO SEM API KEY
    # ========================================================

    resposta = cliente.post(
        "/api/registrar-acesso",
        json={
            "codigo_qr": "EPI-QR-REGISTRO",
            "capacete_detectado": True,
            "oculos_detectado": True,
        },
    )

    dados = resposta.get_json()

    assert resposta.status_code == 401
    assert dados["status"] == "NAO_AUTORIZADO"

    # ========================================================
    # REQUISIÇÃO SEM JSON
    # ========================================================

    resposta = cliente.post(
        "/api/registrar-acesso",
        headers=CABECALHO_AUTORIZADO,
    )

    dados = resposta.get_json()

    assert resposta.status_code == 400
    assert dados["status"] == "REQUISICAO_INVALIDA"

    # ========================================================
    # QR CODE VAZIO
    # ========================================================

    resposta = cliente.post(
        "/api/registrar-acesso",
        json={
            "codigo_qr": "",
            "capacete_detectado": True,
            "oculos_detectado": True,
        },
        headers=CABECALHO_AUTORIZADO,
    )

    dados = resposta.get_json()

    assert resposta.status_code == 400
    assert dados["status"] == "CODIGO_QR_OBRIGATORIO"

    # ========================================================
    # DETECÇÃO DE EPI INVÁLIDA
    # ========================================================

    resposta = cliente.post(
        "/api/registrar-acesso",
        json={
            "codigo_qr": "EPI-QR-REGISTRO",
            "capacete_detectado": "sim",
            "oculos_detectado": True,
        },
        headers=CABECALHO_AUTORIZADO,
    )

    dados = resposta.get_json()

    assert resposta.status_code == 400
    assert dados["status"] == "DETECCAO_INVALIDA"

    # ========================================================
    # QR NÃO CADASTRADO
    # ========================================================

    registro_negado = criar_registro_simulado(
        resultado="NEGADO",
        qr_valido=False,
    )

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=None,
    ), patch(
        "backend.app.web.registrar_acesso",
        return_value=registro_negado,
    ) as funcao_registrar:
        resposta = cliente.post(
            "/api/registrar-acesso",
            json={
                "codigo_qr": "QR-DESCONHECIDO",
                "capacete_detectado": False,
                "oculos_detectado": False,
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()

    assert resposta.status_code == 201
    assert dados["status"] == "ACESSO_REGISTRADO"
    assert dados["registro"]["resultado"] == "NEGADO"
    assert dados["registro"]["qr_valido"] is False

    argumentos = funcao_registrar.call_args.kwargs

    assert argumentos["resultado"] == "NEGADO"
    assert argumentos["qr_valido"] is False
    assert argumentos["colaborador_id"] is None
    assert argumentos["cartao_id"] is None

    # ========================================================
    # CARTÃO CANCELADO
    # ========================================================

    cartao_cancelado = dict(CARTAO_VALIDO)
    cartao_cancelado["status_cartao"] = "CANCELADO"

    registro_cancelado = criar_registro_simulado(
        resultado="NEGADO",
        qr_valido=False,
        colaborador_id=20,
        cartao_id=10,
    )

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=cartao_cancelado,
    ), patch(
        "backend.app.web.registrar_acesso",
        return_value=registro_cancelado,
    ) as funcao_registrar:
        resposta = cliente.post(
            "/api/registrar-acesso",
            json={
                "codigo_qr": "EPI-QR-CANCELADO",
                "capacete_detectado": True,
                "oculos_detectado": True,
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()
    argumentos = funcao_registrar.call_args.kwargs

    assert resposta.status_code == 201
    assert dados["registro"]["resultado"] == "NEGADO"
    assert argumentos["resultado"] == "NEGADO"
    assert argumentos["qr_valido"] is False
    assert argumentos["motivo"] == "Cartão cancelado."

    # ========================================================
    # COLABORADOR INATIVO
    # ========================================================

    colaborador_inativo = dict(CARTAO_VALIDO)
    colaborador_inativo["colaborador_ativo"] = False

    registro_inativo = criar_registro_simulado(
        resultado="NEGADO",
        qr_valido=False,
        colaborador_id=20,
        cartao_id=10,
    )

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=colaborador_inativo,
    ), patch(
        "backend.app.web.registrar_acesso",
        return_value=registro_inativo,
    ) as funcao_registrar:
        resposta = cliente.post(
            "/api/registrar-acesso",
            json={
                "codigo_qr": "EPI-QR-INATIVO",
                "capacete_detectado": True,
                "oculos_detectado": True,
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()
    argumentos = funcao_registrar.call_args.kwargs

    assert resposta.status_code == 201
    assert dados["registro"]["resultado"] == "NEGADO"
    assert argumentos["resultado"] == "NEGADO"
    assert argumentos["qr_valido"] is False
    assert argumentos["motivo"] == "Colaborador inativo."

    # ========================================================
    # ACESSO LIBERADO
    # ========================================================

    registro_liberado = criar_registro_simulado(
        resultado="LIBERADO",
        qr_valido=True,
        colaborador_id=20,
        cartao_id=10,
        capacete_detectado=True,
        oculos_detectado=True,
    )

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=CARTAO_VALIDO,
    ), patch(
        "backend.app.web.registrar_acesso",
        return_value=registro_liberado,
    ) as funcao_registrar:
        resposta = cliente.post(
            "/api/registrar-acesso",
            json={
                "codigo_qr": "EPI-QR-REGISTRO",
                "capacete_detectado": True,
                "oculos_detectado": True,
                "confianca_capacete": 0.95,
                "confianca_oculos": 0.92,
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()
    argumentos = funcao_registrar.call_args.kwargs

    assert resposta.status_code == 201
    assert dados["status"] == "ACESSO_REGISTRADO"
    assert dados["registro"]["resultado"] == "LIBERADO"
    assert dados["registro"]["qr_valido"] is True

    assert argumentos["resultado"] == "LIBERADO"
    assert argumentos["qr_valido"] is True
    assert argumentos["colaborador_id"] == 20
    assert argumentos["cartao_id"] == 10
    assert argumentos["capacete_detectado"] is True
    assert argumentos["oculos_detectado"] is True

    # ========================================================
    # ACESSO NEGADO POR EPI AUSENTE
    # ========================================================

    registro_sem_capacete = criar_registro_simulado(
        resultado="NEGADO",
        qr_valido=True,
        colaborador_id=20,
        cartao_id=10,
        capacete_detectado=False,
        oculos_detectado=True,
    )

    with patch(
        "backend.app.web.buscar_cartao_por_qr",
        return_value=CARTAO_VALIDO,
    ), patch(
        "backend.app.web.registrar_acesso",
        return_value=registro_sem_capacete,
    ) as funcao_registrar:
        resposta = cliente.post(
            "/api/registrar-acesso",
            json={
                "codigo_qr": "EPI-QR-REGISTRO",
                "capacete_detectado": False,
                "oculos_detectado": True,
                "confianca_capacete": 0.20,
                "confianca_oculos": 0.93,
            },
            headers=CABECALHO_AUTORIZADO,
        )

    dados = resposta.get_json()
    argumentos = funcao_registrar.call_args.kwargs

    assert resposta.status_code == 201
    assert dados["registro"]["resultado"] == "NEGADO"
    assert dados["registro"]["qr_valido"] is True

    assert argumentos["resultado"] == "NEGADO"
    assert argumentos["motivo"] == (
        "EPI não detectado: capacete."
    )

    print("\nTESTE APROVADO")
    print("Rota protegida pela API_KEY.")
    print("Requisições inválidas tratadas corretamente.")
    print("QR desconhecido registrado como NEGADO.")
    print("Cartão cancelado registrado como NEGADO.")
    print("Colaborador inativo registrado como NEGADO.")
    print("EPIs completos resultaram em LIBERADO.")
    print("EPI ausente resultou em NEGADO.")
    print("Nenhum dado real do banco foi alterado.")


if __name__ == "__main__":
    testar_api_registro_acesso()