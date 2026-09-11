import os
from pathlib import Path
from time import monotonic

import cv2
from dotenv import load_dotenv

from backend.app.cliente_api import validar_qrcode_api
from backend.app.leitor_qrcode import (
    STATUS_AGUARDANDO_QR,
    STATUS_IDENTIFICADO,
    STATUS_NAO_CADASTRADO,
    criar_detector_qrcode,
    ler_qrcode_no_frame,
)


PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(
    os.getenv("CAMERA_INDEX", "0")
)

TEMPO_PARA_NOVA_LEITURA = 1.5
TEMPO_REPETIR_FALHA_API = 3.0

STATUS_CARTAO_CANCELADO = "CARTAO_CANCELADO"
STATUS_COLABORADOR_INATIVO = "COLABORADOR_INATIVO"
STATUS_API_INDISPONIVEL = "API_INDISPONIVEL"
STATUS_RESPOSTA_INVALIDA = "RESPOSTA_INVALIDA"
STATUS_CODIGO_QR_INVALIDO = "CODIGO_QR_INVALIDO"

STATUS_DE_FALHA_API = {
    STATUS_API_INDISPONIVEL,
    STATUS_RESPOSTA_INVALIDA,
}


def desenhar_contorno(
    frame,
    pontos,
    cor,
):
    """Desenha o contorno do QR Code."""

    if pontos is None:
        return

    pontos_desenho = (
        pontos
        .astype(int)
        .reshape(-1, 2)
    )

    cv2.polylines(
        frame,
        [pontos_desenho],
        True,
        cor,
        3,
    )


def escrever_status(
    frame,
    texto,
    cor,
):
    """Exibe o estado atual do monitoramento."""

    cv2.rectangle(
        frame,
        (0, 0),
        (frame.shape[1], 70),
        (20, 20, 20),
        -1,
    )

    cv2.putText(
        frame,
        texto[:65],
        (20, 43),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        cor,
        2,
    )


def consultar_qrcode_na_api(
    codigo_qr,
    pontos,
):
    """
    Consulta o QR Code na API e acrescenta
    os dados relacionados ao frame.
    """

    try:
        resultado = validar_qrcode_api(
            codigo_qr
        )

    except ValueError as erro:
        resultado = {
            "status": STATUS_CODIGO_QR_INVALIDO,
            "mensagem": str(erro),
            "qr_valido": False,
            "colaborador": None,
        }

    return {
        **resultado,
        "codigo_qr": codigo_qr,
        "pontos": pontos,
    }


def executar_monitoramento():
    """
    Executa o monitoramento real da câmera.

    O QR Code é detectado localmente pelo OpenCV, mas sua
    validação é realizada pela API configurada no .env.

    Este processo não acessa o PostgreSQL diretamente.
    """

    camera = cv2.VideoCapture(
        CAMERA_INDEX
    )

    detector = criar_detector_qrcode()

    ultimo_codigo_consultado = None
    ultimo_resultado = None
    horario_ultima_consulta = 0.0
    inicio_ausencia_qr = None

    if not camera.isOpened():
        raise RuntimeError(
            f"Não foi possível abrir "
            f"a câmera {CAMERA_INDEX}."
        )

    print("\nMONITORAMENTO INICIADO")
    print(f"Câmera utilizada: {CAMERA_INDEX}")
    print(
        "A validação do QR Code será feita pela API."
    )
    print(
        "Apresente o QR Code de um colaborador cadastrado."
    )
    print("Pressione Q para encerrar.")

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                raise RuntimeError(
                    "Não foi possível capturar "
                    "a imagem da câmera."
                )

            leitura = ler_qrcode_no_frame(
                frame=frame,
                detector=detector,
            )

            codigo_qr = leitura["codigo_qr"]
            pontos = leitura["pontos"]

            if codigo_qr is None:
                resultado = {
                    "status": STATUS_AGUARDANDO_QR,
                    "mensagem": (
                        "Aguardando apresentacao "
                        "do QR Code."
                    ),
                    "codigo_qr": None,
                    "qr_valido": None,
                    "pontos": pontos,
                    "colaborador": None,
                }

                if inicio_ausencia_qr is None:
                    inicio_ausencia_qr = monotonic()

                tempo_sem_qr = (
                    monotonic()
                    - inicio_ausencia_qr
                )

                if (
                    tempo_sem_qr
                    >= TEMPO_PARA_NOVA_LEITURA
                ):
                    ultimo_codigo_consultado = None
                    ultimo_resultado = None
                    horario_ultima_consulta = 0.0

            else:
                inicio_ausencia_qr = None
                horario_atual = monotonic()

                falha_anterior_da_api = (
                    ultimo_resultado is not None
                    and ultimo_resultado.get("status")
                    in STATUS_DE_FALHA_API
                )

                tempo_para_repetir = (
                    horario_atual
                    - horario_ultima_consulta
                    >= TEMPO_REPETIR_FALHA_API
                )

                precisa_consultar = (
                    codigo_qr
                    != ultimo_codigo_consultado
                    or ultimo_resultado is None
                    or (
                        falha_anterior_da_api
                        and tempo_para_repetir
                    )
                )

                if precisa_consultar:
                    resultado = consultar_qrcode_na_api(
                        codigo_qr=codigo_qr,
                        pontos=pontos,
                    )

                    ultimo_codigo_consultado = codigo_qr
                    ultimo_resultado = resultado
                    horario_ultima_consulta = horario_atual

                    print(
                        "\n"
                        + resultado.get(
                            "mensagem",
                            "Resultado sem mensagem.",
                        )
                    )

                else:
                    resultado = {
                        **ultimo_resultado,
                        "pontos": pontos,
                    }

            status = resultado["status"]
            colaborador = resultado.get("colaborador")

            if (
                status == STATUS_IDENTIFICADO
                and colaborador is not None
            ):
                desenhar_contorno(
                    frame,
                    pontos,
                    (0, 255, 0),
                )

                escrever_status(
                    frame,
                    (
                        "Identificado: "
                        f"{colaborador['nome']} - "
                        f"{colaborador['matricula']}"
                    ),
                    (0, 255, 0),
                )

            elif status == STATUS_CARTAO_CANCELADO:
                desenhar_contorno(
                    frame,
                    pontos,
                    (0, 0, 255),
                )

                escrever_status(
                    frame,
                    "Cartao cancelado",
                    (0, 0, 255),
                )

            elif status == STATUS_COLABORADOR_INATIVO:
                desenhar_contorno(
                    frame,
                    pontos,
                    (0, 0, 255),
                )

                escrever_status(
                    frame,
                    "Colaborador inativo",
                    (0, 0, 255),
                )

            elif status in {
                STATUS_NAO_CADASTRADO,
                STATUS_CODIGO_QR_INVALIDO,
            }:
                desenhar_contorno(
                    frame,
                    pontos,
                    (0, 0, 255),
                )

                escrever_status(
                    frame,
                    "QR Code nao autorizado",
                    (0, 0, 255),
                )

            elif status in STATUS_DE_FALHA_API:
                desenhar_contorno(
                    frame,
                    pontos,
                    (0, 165, 255),
                )

                escrever_status(
                    frame,
                    "API indisponivel - tentando novamente",
                    (0, 165, 255),
                )

            else:
                escrever_status(
                    frame,
                    "Aguardando QR Code - Q para sair",
                    (0, 255, 255),
                )

            cv2.imshow(
                "Monitoramento de acesso",
                frame,
            )

            if (
                cv2.waitKey(1) & 0xFF
                == ord("q")
            ):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

        print("\nMONITORAMENTO ENCERRADO")
        print("Câmera liberada corretamente.")


if __name__ == "__main__":
    executar_monitoramento()