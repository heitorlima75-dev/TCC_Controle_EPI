from base64 import b64encode
from io import BytesIO
from pathlib import Path

import qrcode

from flask import (
    Flask,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)

from backend.app.banco import (
    buscar_cartao_valido_por_colaborador,
    buscar_colaborador_por_id,
    listar_colaboradores_com_cartao,
)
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
    # VISUALIZAÇÃO DO QR CODE
    # ========================================================

    @app.get("/colaboradores/<int:colaborador_id>/qrcode")
    def visualizar_qrcode(colaborador_id):
        colaborador = None
        imagem_qrcode = None
        erro = None
        status_http = 200

        try:
            colaborador = buscar_colaborador_por_id(
                colaborador_id
            )

            if colaborador is None:
                erro = "Colaborador não encontrado."
                status_http = 404

            elif not colaborador["ativo"]:
                erro = (
                    "O colaborador está inativo. "
                    "O QR Code está indisponível."
                )
                status_http = 403

            else:
                cartao = buscar_cartao_valido_por_colaborador(
                    colaborador_id
                )

                if cartao is None:
                    erro = (
                        "Este colaborador não possui "
                        "um cartão válido."
                    )
                    status_http = 409

                else:
                    # Reproduz o QR Code já salvo no banco.
                    # Não cria outro cartão nem altera seu código.
                    # A imagem é montada apenas em memória.
                    with BytesIO() as buffer:
                        qrcode.make(
                            cartao["codigo_qr"]
                        ).save(
                            buffer,
                            format="PNG",
                        )

                        imagem_qrcode = b64encode(
                            buffer.getvalue()
                        ).decode("ascii")

        except Exception:
            app.logger.exception(
                "Erro ao visualizar QR Code do colaborador."
            )

            erro = (
                "Não foi possível carregar o QR Code. "
                "Tente novamente."
            )
            status_http = 503

        resposta = make_response(
            render_template(
                "qrcode_colaborador.html",
                colaborador=colaborador,
                imagem_qrcode=imagem_qrcode,
                erro=erro,
            ),
            status_http,
        )

        # Evita armazenar a página do cartão em cache.
        resposta.headers["Cache-Control"] = "no-store, private"
        resposta.headers["Referrer-Policy"] = "no-referrer"

        return resposta

    # ========================================================
    # ACESSOS
    # ========================================================

    @app.route("/acessos")
    def acessos():
        return render_template("acessos.html")

    return app