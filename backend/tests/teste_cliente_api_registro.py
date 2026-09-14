from unittest.mock import Mock, patch

import requests

from backend.app.cliente_api import (
    registrar_acesso_api,
)


CHAVE_API_TESTE = (
    "chave-api-segura-utilizada-apenas-nos-testes-123456"
)


def testar_cliente_api_registro():
    """
    Testa o envio do resultado dos EPIs sem acessar
    servidor ou banco de dados reais.
    """

    # ========================================================
    # ACESSO LIBERADO
    # ========================================================

    resposta_liberada = Mock()
    resposta_liberada.status_code = 201

    resposta_liberada.json.return_value = {
        "status": "ACESSO_REGISTRADO",
        "mensagem": (
            "Todos os EPIs obrigatórios "
            "foram detectados."
        ),
        "registro": {
            "id": 100,
            "resultado": "LIBERADO",
            "qr_valido": True,
            "colaborador_id": 20,
            "cartao_id": 10,
            "capacete_detectado": True,
            "oculos_detectado": True,
            "data_hora": "2026-09-14T12:00:00+00:00",
        },
    }

    with patch(
        "backend.app.cliente_api.obter_chave_api",
        return_value=CHAVE_API_TESTE,
    ), patch(
        "backend.app.cliente_api.requests.post",
        return_value=resposta_liberada,
    ) as requisicao:
        resultado = registrar_acesso_api(
            codigo_qr="EPI-QR-REGISTRO",
            capacete_detectado=True,
            oculos_detectado=True,
            confianca_capacete=0.95,
            confianca_oculos=0.92,
        )

    assert resultado["status"] == "ACESSO_REGISTRADO"
    assert resultado["http_status"] == 201

    assert resultado["registro"]["resultado"] == (
        "LIBERADO"
    )

    argumentos = requisicao.call_args

    assert argumentos.args[0].endswith(
        "/api/registrar-acesso"
    )

    assert argumentos.kwargs["headers"] == {
        "Authorization": f"Bearer {CHAVE_API_TESTE}",
    }

    assert argumentos.kwargs["json"] == {
        "codigo_qr": "EPI-QR-REGISTRO",
        "capacete_detectado": True,
        "oculos_detectado": True,
        "confianca_capacete": 0.95,
        "confianca_oculos": 0.92,
    }

    assert argumentos.kwargs["timeout"] > 0

    # ========================================================
    # ACESSO NEGADO
    # ========================================================

    resposta_negada = Mock()
    resposta_negada.status_code = 201

    resposta_negada.json.return_value = {
        "status": "ACESSO_REGISTRADO",
        "mensagem": "EPI não detectado: capacete.",
        "registro": {
            "id": 101,
            "resultado": "NEGADO",
            "qr_valido": True,
            "colaborador_id": 20,
            "cartao_id": 10,
            "capacete_detectado": False,
            "oculos_detectado": True,
            "data_hora": "2026-09-14T12:01:00+00:00",
        },
    }

    with patch(
        "backend.app.cliente_api.obter_chave_api",
        return_value=CHAVE_API_TESTE,
    ), patch(
        "backend.app.cliente_api.requests.post",
        return_value=resposta_negada,
    ):
        resultado = registrar_acesso_api(
            codigo_qr="EPI-QR-REGISTRO",
            capacete_detectado=False,
            oculos_detectado=True,
            confianca_capacete=0.20,
            confianca_oculos=0.93,
        )

    assert resultado["status"] == "ACESSO_REGISTRADO"
    assert resultado["http_status"] == 201

    assert resultado["registro"]["resultado"] == (
        "NEGADO"
    )

    # ========================================================
    # API INDISPONÍVEL
    # ========================================================

    with patch(
        "backend.app.cliente_api.obter_chave_api",
        return_value=CHAVE_API_TESTE,
    ), patch(
        "backend.app.cliente_api.requests.post",
        side_effect=requests.ConnectionError(
            "Servidor indisponível"
        ),
    ):
        resultado = registrar_acesso_api(
            codigo_qr="EPI-QR-REGISTRO",
            capacete_detectado=True,
            oculos_detectado=True,
        )

    assert resultado["status"] == "API_INDISPONIVEL"
    assert resultado["http_status"] is None

    # ========================================================
    # DADOS INVÁLIDOS
    # ========================================================

    try:
        registrar_acesso_api(
            codigo_qr="EPI-QR-REGISTRO",
            capacete_detectado="sim",
            oculos_detectado=True,
        )

    except ValueError:
        pass

    else:
        raise AssertionError(
            "Detecção inválida deveria gerar ValueError."
        )

    try:
        registrar_acesso_api(
            codigo_qr="EPI-QR-REGISTRO",
            capacete_detectado=True,
            oculos_detectado=True,
            confianca_capacete=1.5,
        )

    except ValueError:
        pass

    else:
        raise AssertionError(
            "Confiança inválida deveria gerar ValueError."
        )

    print("\nTESTE APROVADO")
    print("Cliente enviou os resultados dos EPIs.")
    print("API_KEY foi enviada no cabeçalho Bearer.")
    print("Acesso liberado interpretado corretamente.")
    print("Acesso negado interpretado corretamente.")
    print("Falha de comunicação tratada corretamente.")
    print("Dados inválidos foram recusados.")
    print("Nenhum servidor ou banco real foi alterado.")


if __name__ == "__main__":
    testar_cliente_api_registro()