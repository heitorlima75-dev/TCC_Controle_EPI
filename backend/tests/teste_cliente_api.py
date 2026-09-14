from unittest.mock import Mock, patch

import requests

from backend.app.cliente_api import (
    validar_qrcode_api,
)


CHAVE_API_TESTE = (
    "chave-api-segura-utilizada-apenas-nos-testes-123456"
)


def testar_cliente_api():
    """
    Testa o cliente HTTP sem acessar servidor
    ou banco de dados reais.
    """

    # ========================================================
    # QR CODE VÁLIDO
    # ========================================================

    resposta_http = Mock()
    resposta_http.status_code = 200

    resposta_http.json.return_value = {
        "status": "IDENTIFICADO",
        "mensagem": "Colaborador identificado.",
        "qr_valido": True,
        "colaborador": {
            "id": 1,
            "nome": "Colaborador Teste",
            "matricula": "COL-000001",
            "setor": "Automação",
            "funcao": "Técnico",
        },
        "cartao": {
            "id": 1,
            "status": "VALIDO",
        },
    }

    with patch(
        "backend.app.cliente_api.obter_chave_api",
        return_value=CHAVE_API_TESTE,
    ), patch(
        "backend.app.cliente_api.requests.post",
        return_value=resposta_http,
    ) as requisicao:
        resultado = validar_qrcode_api(
            "EPI-QR-VALIDO"
        )

    assert resultado["status"] == "IDENTIFICADO"
    assert resultado["qr_valido"] is True
    assert resultado["http_status"] == 200

    assert resultado["colaborador"]["matricula"] == (
        "COL-000001"
    )

    argumentos = requisicao.call_args

    assert argumentos.args[0].endswith(
        "/api/validar-qrcode"
    )

    assert argumentos.kwargs["json"] == {
        "codigo_qr": "EPI-QR-VALIDO",
    }

    assert argumentos.kwargs["headers"] == {
        "Authorization": f"Bearer {CHAVE_API_TESTE}",
    }

    assert argumentos.kwargs["timeout"] > 0

    # ========================================================
    # CARTÃO CANCELADO
    # ========================================================

    resposta_cancelada = Mock()
    resposta_cancelada.status_code = 403

    resposta_cancelada.json.return_value = {
        "status": "CARTAO_CANCELADO",
        "mensagem": "Cartão cancelado.",
        "qr_valido": False,
        "colaborador": None,
    }

    with patch(
        "backend.app.cliente_api.obter_chave_api",
        return_value=CHAVE_API_TESTE,
    ), patch(
        "backend.app.cliente_api.requests.post",
        return_value=resposta_cancelada,
    ) as requisicao_cancelada:
        resultado = validar_qrcode_api(
            "EPI-QR-CANCELADO"
        )

    assert resultado["status"] == "CARTAO_CANCELADO"
    assert resultado["qr_valido"] is False
    assert resultado["http_status"] == 403

    assert requisicao_cancelada.call_args.kwargs[
        "headers"
    ] == {
        "Authorization": f"Bearer {CHAVE_API_TESTE}",
    }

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
        resultado = validar_qrcode_api(
            "EPI-QR-TESTE"
        )

    assert resultado["status"] == "API_INDISPONIVEL"
    assert resultado["qr_valido"] is False
    assert resultado["http_status"] is None

    # ========================================================
    # CÓDIGO VAZIO
    # ========================================================

    try:
        validar_qrcode_api("")

    except ValueError:
        pass

    else:
        raise AssertionError(
            "QR Code vazio deveria gerar ValueError."
        )

    print("\nTESTE APROVADO")
    print("Cliente HTTP enviou o QR Code corretamente.")
    print("Cabeçalho Bearer enviado corretamente.")
    print("Resposta de QR válido interpretada corretamente.")
    print("Cartão cancelado interpretado corretamente.")
    print("Falha de comunicação tratada corretamente.")
    print("Nenhum servidor ou banco real foi alterado.")


if __name__ == "__main__":
    testar_cliente_api()