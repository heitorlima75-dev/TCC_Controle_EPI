from unittest.mock import patch

from backend.app.web import criar_app


COLABORADOR_EXEMPLO = {
    "id": 1,
    "nome": "Colaborador Web",
    "matricula": "COL-000001",
    "setor": "Automação",
    "funcao": "Técnico",
    "ativo": True,
    "criado_em": None,
    "cartao_id": 1,
    "codigo_qr": "EPI-TESTE-WEB",
    "status_cartao": "VALIDO",
    "cartao_criado_em": None,
    "invalidado_em": None,
    "motivo_invalidacao": None,
}

RESUMO_EXEMPLO = {
    "total_colaboradores": 1,
    "acessos_liberados": 0,
    "acessos_negados": 0,
}


def criar_aplicacao_teste():
    """Cria a aplicação com login e CSRF desativados no teste."""

    app = criar_app()

    app.config.update(
        TESTING=True,
        LOGIN_DISABLED=True,
        WTF_CSRF_ENABLED=False,
        SESSION_COOKIE_SECURE=False,
    )

    return app


def testar_paginas():
    """Testa as páginas sem depender de um PostgreSQL ativo."""

    app = criar_aplicacao_teste()
    cliente = app.test_client()

    with patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[COLABORADOR_EXEMPLO],
    ), patch(
        "backend.app.web.obter_resumo_dashboard",
        return_value=RESUMO_EXEMPLO,
    ), patch(
        "backend.app.web.listar_registros_acesso",
        return_value=[],
    ):
        paginas = {
            "/": b"Dashboard",
            "/colaboradores": b"Colaboradores",
            "/acessos": b"Registros de Acesso",
        }

        for rota, texto_esperado in paginas.items():
            resposta = cliente.get(rota)

            assert resposta.status_code == 200
            assert texto_esperado in resposta.data

            print(
                f"{rota} funcionando "
                f"(HTTP {resposta.status_code})"
            )

        resposta_colaboradores = cliente.get(
            "/colaboradores"
        )

        assert (
            b"Colaborador Web"
            in resposta_colaboradores.data
        )

        assert (
            b"COL-000001"
            in resposta_colaboradores.data
        )

        assert (
            b"VALIDO"
            in resposta_colaboradores.data
        )

    print("\nTESTE APROVADO")
    print(
        "Páginas e listagem de colaboradores funcionando."
    )


def testar_cadastro_pelo_frontend():
    """Testa o POST do modal sem gravar dados reais."""

    app = criar_aplicacao_teste()
    cliente = app.test_client()

    resultado_cadastro = {
        "colaborador": COLABORADOR_EXEMPLO,
        "cartao": {
            "id": 1,
            "colaborador_id": 1,
            "codigo_qr": "EPI-TESTE-WEB",
            "status": "VALIDO",
        },
        "caminho_qrcode": (
            "storage/qrcodes/"
            "qr_COL-000001.png"
        ),
    }

    with patch(
        "backend.app.web.cadastrar_colaborador_com_qrcode",
        return_value=resultado_cadastro,
    ) as cadastrar_mock, patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[COLABORADOR_EXEMPLO],
    ):
        resposta = cliente.post(
            "/colaboradores",
            data={
                "nome": "Colaborador Web",
                "setor": "Automação",
                "funcao": "Técnico",
            },
            follow_redirects=True,
        )

    assert resposta.status_code == 200

    assert (
        b"COL-000001"
        in resposta.data
    )

    assert (
        b"cadastrado com sucesso"
        in resposta.data
    )

    cadastrar_mock.assert_called_once_with(
        nome="Colaborador Web",
        setor="Automação",
        funcao="Técnico",
    )

    print("Cadastro pelo modal funcionando.")


def testar_validacao_do_formulario():
    """Confirma que erros aparecem no próprio modal."""

    app = criar_aplicacao_teste()
    cliente = app.test_client()

    with patch(
        "backend.app.web.cadastrar_colaborador_com_qrcode",
        side_effect=ValueError(
            "O nome não pode estar vazio."
        ),
    ), patch(
        "backend.app.web.listar_colaboradores_com_cartao",
        return_value=[],
    ):
        resposta = cliente.post(
            "/colaboradores",
            data={
                "nome": "",
                "setor": "Automação",
                "funcao": "Técnico",
            },
        )

    assert resposta.status_code == 200

    assert (
        b"O nome n\xc3\xa3o pode estar vazio."
        in resposta.data
    )

    assert (
        b'data-modal="novo-colaborador"'
        in resposta.data
    )

    assert (
        b'aria-hidden="false"'
        in resposta.data
    )

    print("Validação do formulário funcionando.")


if __name__ == "__main__":
    testar_paginas()
    testar_cadastro_pelo_frontend()
    testar_validacao_do_formulario()