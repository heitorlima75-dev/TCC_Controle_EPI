from base64 import b64encode
from io import BytesIO
from pathlib import Path

import qrcode
import hmac
import os
from functools import wraps
from dotenv import load_dotenv
from flask import (
    Flask,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)

from backend.app.banco import (
    buscar_cartao_por_qr,
    buscar_cartao_valido_por_colaborador,
    buscar_colaborador_por_id,
    conectar,
    definir_status_colaborador,
    listar_colaboradores_com_cartao,
    listar_registros_acesso,
    obter_resumo_dashboard,
)
from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
    reemitir_cartao_com_qrcode,
)


PASTA_PROJETO = Path(__file__).resolve().parents[2]

PASTA_TEMPLATES = PASTA_PROJETO / "frontend" / "templates"
PASTA_STATIC = PASTA_PROJETO / "frontend" / "static"
load_dotenv(PASTA_PROJETO / ".env")

def criar_app():
    """Cria e configura a aplicação Flask."""

    app = Flask(
        __name__,
        template_folder=str(PASTA_TEMPLATES),
        static_folder=str(PASTA_STATIC),
    )

    app.config["API_KEY"] = os.getenv(
        "API_KEY",
        "",
    ).strip()

    # ========================================================
    # SEGURANÇA DA API
    # ========================================================

    def exigir_chave_api(funcao):
        """Protege uma rota utilizando uma API Key."""

        @wraps(funcao)
        def rota_protegida(*args, **kwargs):
            chave_esperada = app.config.get(
                "API_KEY",
                "",
            )

            if not chave_esperada:
                app.logger.error(
                    "API_KEY não foi configurada."
                )

                return jsonify(
                    {
                        "status": "CONFIGURACAO_INCOMPLETA",
                        "mensagem": (
                            "A autenticação da API "
                            "não foi configurada."
                        ),
                    }
                ), 503

            autorizacao = request.headers.get(
                "Authorization",
                "",
            ).strip()

            prefixo = "Bearer "

            if not autorizacao.startswith(prefixo):
                resposta = jsonify(
                    {
                        "status": "NAO_AUTORIZADO",
                        "mensagem": (
                            "Credencial da API ausente "
                            "ou inválida."
                        ),
                    }
                )

                resposta.status_code = 401

                resposta.headers[
                    "WWW-Authenticate"
                ] = "Bearer"

                return resposta

            chave_recebida = autorizacao[
                len(prefixo):
            ].strip()

            chave_valida = (
                bool(chave_recebida)
                and hmac.compare_digest(
                    chave_recebida,
                    chave_esperada,
                )
            )

            if not chave_valida:
                resposta = jsonify(
                    {
                        "status": "NAO_AUTORIZADO",
                        "mensagem": (
                            "Credencial da API ausente "
                            "ou inválida."
                        ),
                    }
                )

                resposta.status_code = 401

                resposta.headers[
                    "WWW-Authenticate"
                ] = "Bearer"

                return resposta

            return funcao(*args, **kwargs)

        return rota_protegida

    # ========================================================
    # API - STATUS DO SISTEMA
    # ========================================================

    @app.get("/api/status")
    def api_status():
        conexao = None

        try:
            conexao = conectar()

            with conexao.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()

            resposta = jsonify(
                {
                    "status": "online",
                    "aplicacao": "controle_epi",
                    "banco": "conectado",
                }
            )

            resposta.headers["Cache-Control"] = "no-store"

            return resposta, 200

        except Exception:
            app.logger.exception(
                "Erro ao verificar o status da API."
            )

            resposta = jsonify(
                {
                    "status": "offline",
                    "aplicacao": "controle_epi",
                    "banco": "indisponivel",
                }
            )

            resposta.headers["Cache-Control"] = "no-store"

            return resposta, 503

        finally:
            if conexao is not None:
                conexao.close()
    # ========================================================
    # API - VALIDAÇÃO DO QR CODE
    # ========================================================

    @app.post("/api/validar-qrcode")
    @exigir_chave_api
    def api_validar_qrcode():
        try:
            dados = request.get_json(silent=True)

            if not isinstance(dados, dict):
                return jsonify(
                    {
                        "status": "REQUISICAO_INVALIDA",
                        "mensagem": (
                            "Envie um objeto JSON com o campo "
                            "codigo_qr."
                        ),
                        "qr_valido": False,
                    }
                ), 400

            codigo_qr = dados.get("codigo_qr")

            if codigo_qr is None:
                codigo_qr = ""

            codigo_qr = str(codigo_qr).strip()

            if not codigo_qr:
                return jsonify(
                    {
                        "status": "CODIGO_QR_OBRIGATORIO",
                        "mensagem": (
                            "O campo codigo_qr não pode "
                            "estar vazio."
                        ),
                        "qr_valido": False,
                    }
                ), 400

            if len(codigo_qr) > 100:
                return jsonify(
                    {
                        "status": "CODIGO_QR_INVALIDO",
                        "mensagem": (
                            "O código do QR Code deve ter "
                            "no máximo 100 caracteres."
                        ),
                        "qr_valido": False,
                    }
                ), 400

            cartao = buscar_cartao_por_qr(codigo_qr)

            if cartao is None:
                return jsonify(
                    {
                        "status": "NAO_CADASTRADO",
                        "mensagem": "QR Code não cadastrado.",
                        "qr_valido": False,
                        "colaborador": None,
                    }
                ), 404

            if cartao["status_cartao"] != "VALIDO":
                return jsonify(
                    {
                        "status": "CARTAO_CANCELADO",
                        "mensagem": (
                            "Este cartão foi cancelado e não "
                            "pode identificar o colaborador."
                        ),
                        "qr_valido": False,
                        "colaborador": None,
                    }
                ), 403

            if not cartao["colaborador_ativo"]:
                return jsonify(
                    {
                        "status": "COLABORADOR_INATIVO",
                        "mensagem": (
                            "O colaborador vinculado ao cartão "
                            "está inativo."
                        ),
                        "qr_valido": False,
                        "colaborador": None,
                    }
                ), 403

            return jsonify(
                {
                    "status": "IDENTIFICADO",
                    "mensagem": (
                        f"Colaborador {cartao['nome']} "
                        "identificado."
                    ),
                    "qr_valido": True,
                    "colaborador": {
                        "id": cartao["colaborador_id"],
                        "nome": cartao["nome"],
                        "matricula": cartao["matricula"],
                        "setor": cartao["setor"],
                        "funcao": cartao["funcao"],
                    },
                    "cartao": {
                        "id": cartao["cartao_id"],
                        "status": cartao["status_cartao"],
                    },
                }
            ), 200

        except Exception:
            app.logger.exception(
                "Erro ao validar QR Code pela API."
            )

            return jsonify(
                {
                    "status": "ERRO_INTERNO",
                    "mensagem": (
                        "Não foi possível validar o QR Code. "
                        "Verifique a conexão com o banco."
                    ),
                    "qr_valido": False,
                }
            ), 503                

    # ========================================================
    # DASHBOARD
    # ========================================================

    @app.get("/")
    def dashboard():
        erro = None
        sistema_online = True

        resumo = {
            "total_colaboradores": 0,
            "acessos_liberados": 0,
            "acessos_negados": 0,
        }

        ultimos_acessos = []

        try:
            resumo = obter_resumo_dashboard()

            ultimos_acessos = listar_registros_acesso(
                limite=5
            )

        except Exception:
            app.logger.exception(
                "Erro ao carregar o dashboard."
            )

            sistema_online = False

            erro = (
                "Não foi possível carregar os dados "
                "do dashboard. Verifique a conexão "
                "com o banco de dados."
            )

        return render_template(
            "dashboard.html",
            resumo=resumo,
            ultimos_acessos=ultimos_acessos,
            sistema_online=sistema_online,
            erro=erro,
        )

    # ========================================================
    # COLABORADORES
    # ========================================================

    @app.route(
        "/colaboradores",
        methods=["GET", "POST"],
    )
    def colaboradores():
        erro = None
        mensagem = None
        sistema_online = True

        dados_formulario = {
            "nome": "",
            "setor": "",
            "funcao": "",
        }

        if request.method == "POST":
            dados_formulario = {
                "nome": request.form.get(
                    "nome",
                    "",
                ).strip(),
                "setor": request.form.get(
                    "setor",
                    "",
                ).strip(),
                "funcao": request.form.get(
                    "funcao",
                    "",
                ).strip(),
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
                        matricula=(
                            resultado["colaborador"]["matricula"]
                        ),
                    )
                )

            except ValueError as excecao:
                erro = str(excecao)

            except Exception:
                app.logger.exception(
                    "Erro ao cadastrar colaborador."
                )

                erro = (
                    "Não foi possível cadastrar o colaborador. "
                    "Verifique a conexão com o banco de dados."
                )

        try:
            lista_colaboradores = (
                listar_colaboradores_com_cartao()
            )

        except Exception:
            app.logger.exception(
                "Erro ao listar colaboradores."
            )

            lista_colaboradores = []
            sistema_online = False

            if erro is None:
                erro = (
                    "Não foi possível carregar os colaboradores. "
                    "Verifique a conexão com o banco de dados."
                )

        matricula = request.args.get(
            "matricula",
            "",
        )

        if request.args.get("cadastro") == "sucesso":
            mensagem = (
                f"Colaborador {matricula} "
                "cadastrado com sucesso."
                if matricula
                else "Colaborador cadastrado com sucesso."
            )

        acao = request.args.get("acao")

        if acao == "ativado":
            mensagem = (
                f"Colaborador {matricula} reativado com sucesso."
                if matricula
                else "Colaborador reativado com sucesso."
            )

        elif acao == "desativado":
            mensagem = (
                f"Colaborador {matricula} desativado com sucesso."
                if matricula
                else "Colaborador desativado com sucesso."
            )

        cartao = request.args.get("cartao")

        if cartao == "reemitido":
            mensagem = (
                f"Novo cartão emitido para {matricula}."
                if matricula
                else "Novo cartão emitido com sucesso."
            )

        elif cartao == "reemitido_sem_imagem":
            mensagem = (
                "O novo cartão foi emitido, mas a imagem "
                "local não foi atualizada. O QR Code pode "
                "ser visualizado normalmente pelo sistema."
            )

        erro_url = request.args.get("erro")

        if erro_url and erro is None:
            erro = erro_url

        return render_template(
            "colaboradores.html",
            colaboradores=lista_colaboradores,
            erro=erro,
            mensagem=mensagem,
            dados_formulario=dados_formulario,
            abrir_modal=bool(
                erro and request.method == "POST"
            ),
            sistema_online=sistema_online,
        )

    # ========================================================
    # ATIVAR OU DESATIVAR COLABORADOR
    # ========================================================

    @app.post(
        "/colaboradores/<int:colaborador_id>/status"
    )
    def alterar_status_colaborador(colaborador_id):
        try:
            acao = request.form.get(
                "acao",
                "",
            ).strip().lower()

            if acao not in {
                "ativar",
                "desativar",
            }:
                raise ValueError(
                    "A ação informada é inválida."
                )

            novo_status = acao == "ativar"

            colaborador = definir_status_colaborador(
                colaborador_id=colaborador_id,
                ativo=novo_status,
            )

            return redirect(
                url_for(
                    "colaboradores",
                    acao=(
                        "ativado"
                        if novo_status
                        else "desativado"
                    ),
                    matricula=colaborador["matricula"],
                )
            )

        except ValueError as excecao:
            return redirect(
                url_for(
                    "colaboradores",
                    erro=str(excecao),
                )
            )

        except Exception:
            app.logger.exception(
                "Erro ao alterar status do colaborador."
            )

            return redirect(
                url_for(
                    "colaboradores",
                    erro=(
                        "Não foi possível alterar o status "
                        "do colaborador."
                    ),
                )
            )

    # ========================================================
    # REEMITIR CARTÃO
    # ========================================================

    @app.post(
        "/colaboradores/<int:colaborador_id>/reemitir-cartao"
    )
    def reemitir_cartao_colaborador(colaborador_id):
        try:
            motivo = request.form.get(
                "motivo",
                "",
            ).strip()

            if not motivo:
                motivo = (
                    "Reemissão solicitada pelo "
                    "painel administrativo."
                )

            resultado = reemitir_cartao_com_qrcode(
                colaborador_id=colaborador_id,
                motivo=motivo,
            )

            colaborador = resultado["colaborador"]

            situacao = (
                "reemitido"
                if resultado["imagem_atualizada"]
                else "reemitido_sem_imagem"
            )

            return redirect(
                url_for(
                    "colaboradores",
                    cartao=situacao,
                    matricula=colaborador["matricula"],
                )
            )

        except ValueError as excecao:
            return redirect(
                url_for(
                    "colaboradores",
                    erro=str(excecao),
                )
            )

        except Exception:
            app.logger.exception(
                "Erro ao reemitir cartão."
            )

            return redirect(
                url_for(
                    "colaboradores",
                    erro=(
                        "Não foi possível reemitir "
                        "o cartão do colaborador."
                    ),
                )
            )

    # ========================================================
    # VISUALIZAÇÃO DO QR CODE
    # ========================================================

    @app.get(
        "/colaboradores/<int:colaborador_id>/qrcode"
    )
    def visualizar_qrcode(colaborador_id):
        colaborador = None
        imagem_qrcode = None
        erro = None
        status_http = 200
        sistema_online = True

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
                "Erro ao visualizar QR Code."
            )

            sistema_online = False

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
                sistema_online=sistema_online,
            ),
            status_http,
        )

        resposta.headers[
            "Cache-Control"
        ] = "no-store, private"

        resposta.headers[
            "Referrer-Policy"
        ] = "no-referrer"

        return resposta

    # ========================================================
    # ACESSOS
    # ========================================================

    @app.get("/acessos")
    def acessos():
        erro = None
        sistema_online = True
        registros = []

        try:
            registros = listar_registros_acesso()

        except Exception:
            app.logger.exception(
                "Erro ao carregar os registros de acesso."
            )

            sistema_online = False

            erro = (
                "Não foi possível carregar os registros "
                "de acesso. Verifique a conexão com "
                "o banco de dados."
            )

        return render_template(
            "acessos.html",
            acessos=registros,
            sistema_online=sistema_online,
            erro=erro,
        )

    return app