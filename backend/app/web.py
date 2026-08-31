from pathlib import Path

from flask import Flask, render_template


PASTA_PROJETO = Path(__file__).resolve().parents[2]

PASTA_TEMPLATES = PASTA_PROJETO / "frontend" / "templates"
PASTA_STATIC = PASTA_PROJETO / "frontend" / "static"


def criar_app():
    """Cria e configura a aplicação Flask."""

    app = Flask(
        __name__,
        template_folder=str(PASTA_TEMPLATES),
        static_folder=str(PASTA_STATIC),
    )

    # ========================================================
    # PÁGINA INICIAL / DASHBOARD
    # ========================================================

    @app.route("/")
    def dashboard():
        return render_template("dashboard.html")

    # ========================================================
    # COLABORADORES
    # ========================================================

    @app.route("/colaboradores")
    def colaboradores():
        return render_template("colaboradores.html")

    # ========================================================
    # ACESSOS
    # ========================================================

    @app.route("/acessos")
    def acessos():
        return render_template("acessos.html")

    return app