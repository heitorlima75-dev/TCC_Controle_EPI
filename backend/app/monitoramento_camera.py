import os
from pathlib import Path
from time import monotonic

import cv2
from dotenv import load_dotenv

from backend.app.leitor_qrcode import (
    STATUS_AGUARDANDO_QR,
    STATUS_IDENTIFICADO,
    STATUS_NAO_CADASTRADO,
    criar_detector_qrcode,
    identificar_colaborador_por_codigo,
    ler_qrcode_no_frame,
)


PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(
    os.getenv("CAMERA_INDEX", "0")
)

TEMPO_PARA_NOVA_LEITURA = 1.5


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


def executar_monitoramento():
    """
    Executa o monitoramento real da câmera.

    Este processo não cria colaboradores temporários e não
    remove dados. Ele consulta os cartões já cadastrados no
    banco configurado no arquivo .env.
    """

    camera = cv2.VideoCapture(
        CAMERA_INDEX
    )

    detector = criar_detector_qrcode()

    ultimo_codigo_consultado = None
    ultimo_resultado = None
    inicio_ausencia_qr = None

    if not camera.isOpened():
        raise RuntimeError(
            f"Não foi possível abrir "
            f"a câmera {CAMERA_INDEX}."
        )

    print("\nMONITORAMENTO INICIADO")
    print(f"Câmera utilizada: {CAMERA_INDEX}")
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

            else:
                inicio_ausencia_qr = None

                if (
                    codigo_qr
                    != ultimo_codigo_consultado
                    or ultimo_resultado is None
                ):
                    resultado = (
                        identificar_colaborador_por_codigo(
                            codigo_qr=codigo_qr,
                            pontos=pontos,
                        )
                    )

                    ultimo_codigo_consultado = codigo_qr
                    ultimo_resultado = resultado

                    print(
                        "\n"
                        + resultado["mensagem"]
                    )

                else:
                    resultado = {
                        **ultimo_resultado,
                        "pontos": pontos,
                    }

            status = resultado["status"]
            colaborador = resultado["colaborador"]

            if status == STATUS_IDENTIFICADO:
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

            elif status == STATUS_NAO_CADASTRADO:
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