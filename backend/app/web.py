from pathlib import Path

from flask import (
    Flask,
    redirect,
    render_template,
    request,
    url_for,
)

from backend.app.banco import listar_colaboradores_com_cartao
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)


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

    @app.route("/colaboradores", methods=["GET", "POST"])
    def colaboradores():
        erro = None
        dados_formulario = {
            "nome": "",
            "setor": "",
            "funcao": "",
        }

        if request.method == "POST":
            dados_formulario = {
                "nome": request.form.get("nome", "").strip(),
                "setor": request.form.get("setor", "").strip(),
                "funcao": request.form.get("funcao", "").strip(),
            }

            try:
                resultado = cadastrar_colaborador_com_qrcode(
                    nome=dados_formulario["nome"],
                    setor=dados_formulario["setor"],
                    funcao=dados_formulario["funcao"],
                )

                return redirect(
                    url_for(
                        "colaboradores",
                        cadastro="sucesso",
                        matricula=resultado["colaborador"]["matricula"],
                    )
                )

            except ValueError as excecao:
                erro = str(excecao)

            except Exception:
                app.logger.exception(
                    "Erro ao cadastrar colaborador pelo frontend."
                )
                erro = (
                    "Não foi possível cadastrar o colaborador. "
                    "Verifique a conexão com o banco de dados."
                )

        try:
            lista_colaboradores = listar_colaboradores_com_cartao()

        except Exception:
            app.logger.exception(
                "Erro ao listar colaboradores no frontend."
            )
            lista_colaboradores = []

            if erro is None:
                erro = (
                    "Não foi possível carregar os colaboradores. "
                    "Verifique a conexão com o banco de dados."
                )

        mensagem = None

        if request.args.get("cadastro") == "sucesso":
            matricula = request.args.get("matricula", "")
            mensagem = (
                f"Colaborador {matricula} cadastrado com sucesso."
                if matricula
                else "Colaborador cadastrado com sucesso."
            )

        return render_template(
            "colaboradores.html",
            colaboradores=lista_colaboradores,
            erro=erro,
            mensagem=mensagem,
            dados_formulario=dados_formulario,
            abrir_modal=bool(erro and request.method == "POST"),
        )

    # ========================================================
    # ACESSOS
    # ========================================================

    @app.route("/acessos")
    def acessos():
        return render_template("acessos.html")

    return app
