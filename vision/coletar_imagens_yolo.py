import os
import time
from datetime import datetime
from pathlib import Path

import cv2
from dotenv import load_dotenv


# ============================================================
# CONFIGURAÇÕES
# ============================================================

PASTA_VISION = Path(__file__).resolve().parent
PASTA_PROJETO = PASTA_VISION.parent

load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(
    os.getenv(
        "CAMERA_INDEX",
        "0",
    )
)

PASTA_DATASET = (
    PASTA_VISION
    / "dataset_local"
)

META_POR_CENARIO = 100
INTERVALO_CAPTURA = 0.8

CENARIOS = {
    ord("1"): {
        "pasta": "sem_epis",
        "nome": "SEM CAPACETE E SEM OCULOS",
    },
    ord("2"): {
        "pasta": "somente_capacete",
        "nome": "SOMENTE CAPACETE",
    },
    ord("3"): {
        "pasta": "somente_oculos",
        "nome": "SOMENTE OCULOS",
    },
    ord("4"): {
        "pasta": "capacete_oculos",
        "nome": "CAPACETE E OCULOS",
    },
}


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def abrir_camera(indice):
    """Abre a webcam no Windows."""

    camera = cv2.VideoCapture(
        indice,
        cv2.CAP_DSHOW,
    )

    if camera.isOpened():
        return camera

    camera.release()

    return cv2.VideoCapture(indice)


def preparar_pastas():
    """Cria uma pasta para cada cenário."""

    PASTA_DATASET.mkdir(
        parents=True,
        exist_ok=True,
    )

    for configuracao in CENARIOS.values():
        pasta = (
            PASTA_DATASET
            / configuracao["pasta"]
        )

        pasta.mkdir(
            parents=True,
            exist_ok=True,
        )


def contar_imagens(pasta):
    """Conta as imagens existentes na pasta."""

    return len(
        list(pasta.glob("*.jpg"))
    )


def salvar_imagem(frame, pasta):
    """Salva um frame original, sem o painel."""

    nome_arquivo = (
        datetime.now()
        .strftime("%Y%m%d_%H%M%S_%f")
        + ".jpg"
    )

    caminho = pasta / nome_arquivo

    salvo = cv2.imwrite(
        str(caminho),
        frame,
        [
            cv2.IMWRITE_JPEG_QUALITY,
            95,
        ],
    )

    return salvo, caminho


def desenhar_painel(
    imagem,
    cenario,
    quantidade,
    capturando,
):
    """Mostra instruções e informações na tela."""

    largura = imagem.shape[1]

    cv2.rectangle(
        imagem,
        (0, 0),
        (largura, 145),
        (15, 23, 42),
        -1,
    )

    if cenario is None:
        nome_cenario = (
            "PRESSIONE 1, 2, 3 OU 4"
        )

    else:
        nome_cenario = cenario["nome"]

    estado = (
        "CAPTURANDO"
        if capturando
        else "PAUSADO"
    )

    cor_estado = (
        (0, 220, 0)
        if capturando
        else (0, 180, 255)
    )

    cv2.putText(
        imagem,
        f"Cenario: {nome_cenario}",
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        imagem,
        f"Estado: {estado}",
        (15, 65),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        cor_estado,
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        imagem,
        (
            f"Imagens: {quantidade}"
            f"/{META_POR_CENARIO}"
        ),
        (15, 100),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        imagem,
        (
            "1-4: escolher | "
            "ESPACO: iniciar/pausar | "
            "Q ou ESC: sair"
        ),
        (15, 135),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.52,
        (210, 210, 210),
        1,
        cv2.LINE_AA,
    )


# ============================================================
# COLETA
# ============================================================

def coletar_imagens():
    """Captura imagens para o refinamento do YOLO."""

    preparar_pastas()

    camera = abrir_camera(
        CAMERA_INDEX
    )

    if not camera.isOpened():
        raise RuntimeError(
            "Não foi possível abrir a câmera."
        )

    camera.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        1280,
    )

    camera.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        720,
    )

    cenario_atual = None
    capturando = False
    ultima_captura = 0.0

    print("COLETA DE IMAGENS PARA O YOLO")
    print()
    print("1 - Sem os EPIs")
    print("2 - Somente capacete")
    print("3 - Somente óculos")
    print("4 - Capacete e óculos")
    print()
    print(
        "Depois de escolher, pressione ESPAÇO "
        "para iniciar ou pausar."
    )

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                print(
                    "Não foi possível capturar "
                    "a imagem."
                )
                break

            quantidade = 0

            if cenario_atual is not None:
                pasta_atual = (
                    PASTA_DATASET
                    / cenario_atual["pasta"]
                )

                quantidade = contar_imagens(
                    pasta_atual
                )

                if quantidade >= META_POR_CENARIO:
                    capturando = False

                momento_atual = time.monotonic()

                if (
                    capturando
                    and momento_atual
                    - ultima_captura
                    >= INTERVALO_CAPTURA
                ):
                    salvo, caminho = salvar_imagem(
                        frame,
                        pasta_atual,
                    )

                    if salvo:
                        ultima_captura = (
                            momento_atual
                        )

                        quantidade += 1

                        print(
                            f"[{quantidade}/"
                            f"{META_POR_CENARIO}] "
                            f"{caminho.name}"
                        )

            visualizacao = frame.copy()

            desenhar_painel(
                visualizacao,
                cenario_atual,
                quantidade,
                capturando,
            )

            cv2.imshow(
                "Coleta de imagens - YOLO V2",
                visualizacao,
            )

            tecla = cv2.waitKey(1) & 0xFF

            if tecla in CENARIOS:
                cenario_atual = CENARIOS[tecla]
                capturando = False

                print()
                print(
                    "Cenário selecionado:",
                    cenario_atual["nome"],
                )

                print(
                    "Pressione ESPAÇO "
                    "para começar."
                )

            elif tecla == ord(" "):
                if cenario_atual is None:
                    print(
                        "Escolha primeiro um "
                        "cenário de 1 a 4."
                    )

                else:
                    capturando = not capturando
                    ultima_captura = 0.0

            elif tecla in (
                ord("q"),
                27,
            ):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

    print()
    print("COLETA ENCERRADA")

    total = 0

    for configuracao in CENARIOS.values():
        pasta = (
            PASTA_DATASET
            / configuracao["pasta"]
        )

        quantidade = contar_imagens(
            pasta
        )

        total += quantidade

        print(
            configuracao["nome"],
            ":",
            quantidade,
        )

    print("Total:", total)


if __name__ == "__main__":
    coletar_imagens()