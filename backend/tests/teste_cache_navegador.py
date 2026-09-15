from pathlib import Path

from backend.app.web import criar_app


PASTA_PROJETO = Path(__file__).resolve().parents[2]


def testar_cache_navegador():
    """
    Confirma que páginas do sistema não ficam armazenadas
    depois que a sessão é encerrada.
    """

    app = criar_app()
    app.config["TESTING"] = True

    cliente = app.test_client()

    for rota in (
        "/login",
        "/",
    ):
        resposta = cliente.get(rota)

        cache_control = resposta.headers.get(
            "Cache-Control",
            "",
        )

        assert "no-store" in cache_control
        assert "no-cache" in cache_control
        assert resposta.headers.get("Pragma") == "no-cache"
        assert resposta.headers.get("Expires") == "0"

    caminho_javascript = (
        PASTA_PROJETO
        / "frontend"
        / "static"
        / "js"
        / "dashboard.js"
    )

    conteudo_javascript = caminho_javascript.read_text(
        encoding="utf-8",
    )

    assert "pageshow" in conteudo_javascript
    assert "back_forward" in conteudo_javascript
    assert "window.location.reload()" in conteudo_javascript

    print("\nTESTE APROVADO")
    print("Páginas administrativas não permitem cache.")
    print("Página restaurada pelo histórico será recarregada.")
    print("O Flask poderá verificar novamente a sessão.")


if __name__ == "__main__":
    testar_cache_navegador()