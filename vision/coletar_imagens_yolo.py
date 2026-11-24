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

# Serão coletadas 100 imagens em cada cenário selecionado.
META_POR_CENARIO = 40

# Intervalo entre as fotografias automáticas.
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
    ord("5"): {
        "pasta": "bone_sem_oculos",
        "nome": "BONE SEM OCULOS DE PROTECAO",
    },
    ord("6"): {
        "pasta": "bone_com_oculos",
        "nome": "BONE COM OCULOS DE PROTECAO",
    },
    ord("7"): {
        "pasta": "capacete_sombra",
        "nome": "CAPACETE COM SOMBRA",
    },
}


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def abrir_camera(indice):
    """Abre a webcam, priorizando o DirectShow no Windows."""

    camera = cv2.VideoCapture(
        indice,
        cv2.CAP_DSHOW,
    )

    if camera.isOpened():
        return camera

    camera.release()

    return cv2.VideoCapture(indice)


def preparar_pastas():
    """Cria a pasta principal e uma pasta para cada cenário."""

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
    """Conta as imagens JPG existentes na pasta."""

    return len(
        list(pasta.glob("*.jpg"))
    )


def salvar_imagem(frame, pasta):
    """Salva o frame original sem o painel de informações."""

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
    """Mostra as informações da coleta na imagem."""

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
            "PRESSIONE UMA TECLA DE 1 A 7"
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
            "1-7: escolher | "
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
    """Captura imagens para o treinamento e refinamento do YOLO."""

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
    meta_informada = False

    print("=" * 60)
    print("COLETA DE IMAGENS PARA O YOLO")
    print("=" * 60)
    print()
    print("1 - Sem os EPIs")
    print("2 - Somente capacete")
    print("3 - Somente óculos")
    print("4 - Capacete e óculos")
    print("5 - Boné sem óculos de proteção")
    print("6 - Boné com óculos de proteção")
    print("7 - Capacete com sombra")
    print()
    print(
        "Depois de escolher um cenário, pressione "
        "ESPAÇO para iniciar ou pausar."
    )
    print(
        "Pressione Q ou ESC para encerrar."
    )
    print()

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

                    if not meta_informada:
                        print()
                        print(
                            "Meta atingida para o cenário:"
                        )

                        print(
                            cenario_atual["nome"]
                        )

                        print(
                            "Escolha outro cenário ou "
                            "pressione Q para sair."
                        )

                        meta_informada = True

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
                "Coleta de imagens - YOLO - Refinamento com bone",
                visualizacao,
            )

            tecla = cv2.waitKey(1) & 0xFF

            if tecla in CENARIOS:
                cenario_atual = CENARIOS[tecla]
                capturando = False
                meta_informada = False

                pasta_atual = (
                    PASTA_DATASET
                    / cenario_atual["pasta"]
                )

                quantidade_existente = contar_imagens(
                    pasta_atual
                )

                print()
                print("=" * 60)

                print(
                    "Cenário selecionado:",
                    cenario_atual["nome"],
                )

                print(
                    "Pasta:",
                    pasta_atual,
                )

                print(
                    "Imagens existentes:",
                    quantidade_existente,
                )

                if (
                    quantidade_existente
                    >= META_POR_CENARIO
                ):
                    print(
                        "Este cenário já atingiu "
                        "a meta de imagens."
                    )

                else:
                    print(
                        "Pressione ESPAÇO "
                        "para começar."
                    )

                print("=" * 60)

            elif tecla == ord(" "):
                if cenario_atual is None:
                    print(
                        "Escolha primeiro um "
                        "cenário de 1 a 7."
                    )

                else:
                    pasta_atual = (
                        PASTA_DATASET
                        / cenario_atual["pasta"]
                    )

                    quantidade = contar_imagens(
                        pasta_atual
                    )

                    if quantidade >= META_POR_CENARIO:
                        capturando = False

                        print(
                            "A meta deste cenário "
                            "já foi atingida."
                        )

                    else:
                        capturando = not capturando
                        ultima_captura = 0.0

                        if capturando:
                            print(
                                "Captura iniciada."
                            )

                        else:
                            print(
                                "Captura pausada."
                            )

            elif tecla in (
                ord("q"),
                ord("Q"),
                27,
            ):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

    print()
    print("=" * 60)
    print("COLETA ENCERRADA")
    print("=" * 60)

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

    print()
    print("Total de imagens:", total)

    print(
        "Imagens salvas em:",
        PASTA_DATASET,
    )


if __name__ == "__main__":
    coletar_imagens()