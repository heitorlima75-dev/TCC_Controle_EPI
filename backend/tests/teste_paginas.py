from backend.app.web import criar_app


def testar_paginas():
    """Testa se as páginas principais do sistema estão funcionando."""

    app = criar_app()

    app.config["TESTING"] = True

    cliente = app.test_client()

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
            f"✅ {rota} funcionando "
            f"(HTTP {resposta.status_code})"
        )

    print("\nTESTE APROVADO")
    print("Todas as páginas principais estão funcionando.")


if __name__ == "__main__":
    testar_paginas()