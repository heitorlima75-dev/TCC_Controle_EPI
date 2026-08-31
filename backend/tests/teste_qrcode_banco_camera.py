import os
from pathlib import Path

import cv2
from dotenv import load_dotenv

from backend.app.banco import conectar

from backend.app.cadastro_colaborador import (
    cadastrar_colaborador_com_qrcode,
)

from backend.app.leitor_qrcode import (
    criar_detector_qrcode,
    identificar_colaborador_no_frame,
)


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(
    os.getenv("CAMERA_INDEX", "0")
)


# ============================================================
# LIMPEZA DOS DADOS DE TESTE
# ============================================================

def limpar_dados_teste(
    colaborador_id,
    caminho_qrcode=None,
):
    """
    Remove todos os dados temporários utilizados no teste.

    Ordem:
    1. registros de acesso;
    2. cartões;
    3. colaborador;
    4. imagem do QR Code.
    """

    conexao = conectar()

    try:
        with conexao.cursor() as cursor:

            cursor.execute(
                """
                DELETE FROM registros_acesso
                WHERE colaborador_id = %s;
                """,
                (colaborador_id,),
            )

            cursor.execute(
                """
                DELETE FROM cartoes_acesso
                WHERE colaborador_id = %s;
                """,
                (colaborador_id,),
            )

            cursor.execute(
                """
                DELETE FROM colaboradores
                WHERE id = %s;
                """,
                (colaborador_id,),
            )

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()

    if (
        caminho_qrcode is not None
        and caminho_qrcode.exists()
    ):
        caminho_qrcode.unlink()


# ============================================================
# TESTE
# ============================================================

def testar_qrcode_banco_camera():
    """
    Testa o fluxo completo:

    cadastro_colaborador.py
            ↓
    matrícula automática
            ↓
    cartao_acesso
            ↓
    QR Code
            ↓
    webcam
            ↓
    leitor_qrcode.py
            ↓
    banco.py
            ↓
    PostgreSQL
    """

    camera = None

    colaborador_id = None
    caminho_qrcode = None

    colaborador_identificado = None

    try:

        # ====================================================
        # CADASTRA COLABORADOR + CARTÃO + QR
        # ====================================================

        resultado_cadastro = (
            cadastrar_colaborador_com_qrcode(
                nome="Colaborador Teste Câmera",
                setor="Automação",
                funcao="Técnico",
            )
        )

        colaborador = resultado_cadastro[
            "colaborador"
        ]

        cartao = resultado_cadastro[
            "cartao"
        ]

        caminho_qrcode = Path(
            resultado_cadastro[
                "caminho_qrcode"
            ]
        )

        colaborador_id = colaborador["id"]

        matricula = colaborador["matricula"]

        codigo_qr = cartao["codigo_qr"]

        # ====================================================
        # VALIDA O CADASTRO INICIAL
        # ====================================================

        assert matricula.startswith("COL-")

        assert cartao["status"] == "VALIDO"

        assert (
            cartao["colaborador_id"]
            == colaborador_id
        )

        assert codigo_qr.startswith("EPI-")

        assert caminho_qrcode.exists()

        print("\nCOLABORADOR DE TESTE CRIADO")

        print(
            f"Nome: {colaborador['nome']}"
        )

        print(
            f"Matrícula: {matricula}"
        )

        print(
            f"Cartão: {cartao['status']}"
        )

        print("\nQR Code de teste criado:")

        print(caminho_qrcode)

        # ====================================================
        # INICIA CÂMERA
        # ====================================================

        camera = cv2.VideoCapture(
            CAMERA_INDEX
        )

        detector = criar_detector_qrcode()

        if not camera.isOpened():
            raise RuntimeError(
                f"Não foi possível abrir "
                f"a câmera {CAMERA_INDEX}."
            )

        print("\nTESTE INICIADO")

        print(
            "Mostre o QR Code gerado "
            "para a câmera."
        )

        print(
            "Pressione Q para encerrar."
        )

        # ====================================================
        # LOOP DA CÂMERA
        # ====================================================

        while True:

            sucesso, frame = camera.read()

            if not sucesso:
                raise RuntimeError(
                    "Não foi possível capturar "
                    "a imagem da câmera."
                )

            resultado = (
                identificar_colaborador_no_frame(
                    frame,
                    detector,
                )
            )

            status = resultado["status"]

            pontos = resultado["pontos"]

            colaborador_lido = resultado[
                "colaborador"
            ]

            # =================================================
            # CONTORNO DO QR
            # =================================================

            if pontos is not None:

                pontos_desenho = (
                    pontos
                    .astype(int)
                    .reshape(-1, 2)
                )

                cv2.polylines(
                    frame,
                    [pontos_desenho],
                    True,
                    (0, 255, 0),
                    3,
                )

            # =================================================
            # IDENTIFICADO
            # =================================================

            if status == "IDENTIFICADO":

                colaborador_identificado = (
                    colaborador_lido
                )

                cv2.putText(
                    frame,
                    (
                        "Identificado: "
                        f"{colaborador_lido['nome']}"
                    ),
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2,
                )

                cv2.imshow(
                    "Teste QR Code e banco",
                    frame,
                )

                cv2.waitKey(1500)

                break

            # =================================================
            # QR NÃO AUTORIZADO
            # =================================================

            elif status == "NAO_CADASTRADO":

                cv2.putText(
                    frame,
                    "QR Code nao autorizado",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )

            # =================================================
            # AGUARDANDO QR
            # =================================================

            else:

                cv2.putText(
                    frame,
                    "Mostre o QR Code - Q para sair",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 255),
                    2,
                )

            cv2.imshow(
                "Teste QR Code e banco",
                frame,
            )

            if (
                cv2.waitKey(1) & 0xFF
                == ord("q")
            ):
                break

        # ====================================================
        # VALIDAÇÃO FINAL
        # ====================================================

        if colaborador_identificado is None:
            raise RuntimeError(
                "O teste terminou sem identificar "
                "o colaborador."
            )

        assert (
            colaborador_identificado["id"]
            == colaborador_id
        )

        assert (
            colaborador_identificado["matricula"]
            == matricula
        )

        assert (
            colaborador_identificado["codigo_qr"]
            == codigo_qr
        )

        assert (
            colaborador_identificado["ativo"]
            is True
        )

        assert (
            colaborador_identificado[
                "status_cartao"
            ]
            == "VALIDO"
        )

        assert (
            colaborador_identificado[
                "cartao_id"
            ]
            == cartao["id"]
        )

        # ====================================================
        # RESULTADO
        # ====================================================

        print("\nTESTE APROVADO")

        print(
            "QR Code lido pela webcam."
        )

        print(
            "leitor_qrcode.py funcionando."
        )

        print(
            "Cartão válido localizado "
            "no PostgreSQL."
        )

        print(
            "Colaborador identificado "
            "corretamente."
        )

        print(
            f"Nome: "
            f"{colaborador_identificado['nome']}"
        )

        print(
            f"Matrícula: "
            f"{colaborador_identificado['matricula']}"
        )

        print(
            f"Status do cartão: "
            f"{colaborador_identificado['status_cartao']}"
        )

    except Exception as erro:

        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")

        raise

    finally:

        # ====================================================
        # ENCERRA CÂMERA
        # ====================================================

        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()

        # ====================================================
        # LIMPEZA
        # ====================================================

        if colaborador_id is not None:

            try:

                limpar_dados_teste(
                    colaborador_id,
                    caminho_qrcode,
                )

                print(
                    "Dados e imagem temporários "
                    "removidos."
                )

            except Exception as erro_limpeza:

                print(
                    "Aviso: não foi possível "
                    "limpar os dados temporários."
                )

                print(
                    f"Erro da limpeza: "
                    f"{erro_limpeza}"
                )

        print(
            "Câmera encerrada."
        )


if __name__ == "__main__":
    testar_qrcode_banco_camera()