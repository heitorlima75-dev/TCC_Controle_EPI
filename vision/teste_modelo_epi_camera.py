import os
import time
from pathlib import Path

import cv2
import numpy as np
from dotenv import load_dotenv
from ultralytics import YOLO


# ============================================================
# CAMINHOS E CONFIGURAÇÕES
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

CAMINHO_MODELO = (
    PASTA_VISION
    / "modelos"
    / "controle_epi_yolo26n_webcam_v5_capacete_sombra_best.pt"
)

CONFIANCA_MINIMA = 0.25


# ============================================================
# PARÂMETROS DA CORREÇÃO DE ILUMINAÇÃO
# ============================================================

LIMIAR_BRILHO = 110.0
GAMMA_MINIMO = 1.05
GAMMA_MAXIMO = 1.60


# ============================================================
# ABERTURA DA CÂMERA
# ============================================================

def abrir_camera(indice):
    """Abre a câmera utilizando configuração para Windows."""

    camera = cv2.VideoCapture(
        indice,
        cv2.CAP_DSHOW,
    )

    if camera.isOpened():
        return camera

    camera.release()

    return cv2.VideoCapture(indice)


# ============================================================
# CORREÇÃO AUTOMÁTICA DE ILUMINAÇÃO
# ============================================================

def corrigir_iluminacao(frame):
    """
    Clareia moderadamente a imagem quando a região
    central, onde a pessoa deve ficar, está escura.
    """

    imagem_cinza = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY,
    )

    altura, largura = imagem_cinza.shape

    regiao_central = imagem_cinza[
        int(altura * 0.15):int(altura * 0.90),
        int(largura * 0.25):int(largura * 0.75),
    ]

    if regiao_central.size == 0:
        return frame

    brilho_medio = float(
        regiao_central.mean()
    )

    if brilho_medio >= LIMIAR_BRILHO:
        return frame

    gamma = float(
        np.interp(
            brilho_medio,
            [
                35.0,
                LIMIAR_BRILHO,
            ],
            [
                GAMMA_MAXIMO,
                GAMMA_MINIMO,
            ],
        )
    )

    tabela = np.array(
        [
            (
                (valor / 255.0)
                ** (1.0 / gamma)
            ) * 255
            for valor in range(256)
        ],
        dtype=np.uint8,
    )

    return cv2.LUT(
        frame,
        tabela,
    )


# ============================================================
# CONFIANÇAS DAS CLASSES
# ============================================================

def obter_confiancas(resultado):
    """
    Retorna a maior confiança encontrada para cada classe.
    """

    confiancas = {
        "pessoa": 0.0,
        "capacete": 0.0,
        "oculos_protecao": 0.0,
        "sem_capacete": 0.0,
        "sem_oculos": 0.0,
    }

    if resultado.boxes is None:
        return confiancas

    classes = resultado.boxes.cls.tolist()
    valores = resultado.boxes.conf.tolist()

    for classe, confianca in zip(
        classes,
        valores,
    ):
        nome_classe = resultado.names[
            int(classe)
        ]

        if nome_classe in confiancas:
            confiancas[nome_classe] = max(
                confiancas[nome_classe],
                float(confianca),
            )

    return confiancas


# ============================================================
# PAINEL DE INFORMAÇÕES
# ============================================================

def desenhar_painel(
    imagem,
    confiancas,
    tempo_inferencia,
):
    """Mostra as principais detecções na imagem."""

    altura_painel = 145
    largura = imagem.shape[1]

    cv2.rectangle(
        imagem,
        (0, 0),
        (largura, altura_painel),
        (15, 23, 42),
        -1,
    )

    informacoes = [
        (
            "Pessoa",
            confiancas["pessoa"],
        ),
        (
            "Capacete",
            confiancas["capacete"],
        ),
        (
            "Oculos de protecao",
            confiancas["oculos_protecao"],
        ),
        (
            "Sem capacete",
            confiancas["sem_capacete"],
        ),
        (
            "Sem oculos",
            confiancas["sem_oculos"],
        ),
    ]

    for indice, (
        nome,
        confianca,
    ) in enumerate(informacoes):
        detectado = (
            confianca >= CONFIANCA_MINIMA
        )

        cor = (
            (0, 220, 0)
            if detectado
            else (180, 180, 180)
        )

        texto = (
            f"{nome}: "
            f"{confianca:.0%}"
        )

        cv2.putText(
            imagem,
            texto,
            (
                15 + (indice % 2) * 300,
                30 + (indice // 2) * 35,
            ),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            cor,
            2,
            cv2.LINE_AA,
        )

    cv2.putText(
        imagem,
        (
            f"Inferencia: "
            f"{tempo_inferencia:.1f} ms"
        ),
        (15, 135),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )


# ============================================================
# TESTE PRINCIPAL
# ============================================================

def testar_modelo_camera():
    """Executa o modelo treinado usando a webcam."""

    if not CAMINHO_MODELO.exists():
        raise FileNotFoundError(
            "Modelo não encontrado em: "
            f"{CAMINHO_MODELO}"
        )

    print("Carregando o modelo treinado...")
    print(f"Modelo: {CAMINHO_MODELO}")

    modelo = YOLO(
        str(CAMINHO_MODELO)
    )

    print("Modelo carregado com sucesso.")
    print(
        f"Abrindo a câmera {CAMERA_INDEX}..."
    )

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

    print("Câmera aberta com sucesso.")
    print("Pressione Q ou ESC para encerrar.")
    print()
    print("Faça quatro testes:")
    print("1. Sem os EPIs.")
    print("2. Somente com capacete.")
    print("3. Somente com óculos.")
    print("4. Com capacete e óculos.")

    frames_processados = 0
    tempos_inferencia = []

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                print(
                    "Não foi possível capturar "
                    "o frame da câmera."
                )
                break

            # O YOLO, as caixas e a janela utilizam
            # o mesmo frame com iluminação corrigida.
            frame = corrigir_iluminacao(
                frame
            )

            inicio = time.perf_counter()

            resultado = modelo.predict(
                source=frame,
                conf=CONFIANCA_MINIMA,
                imgsz=640,
                device="cpu",
                verbose=False,
            )[0]

            tempo_inferencia = (
                time.perf_counter() - inicio
            ) * 1000

            tempos_inferencia.append(
                tempo_inferencia
            )

            confiancas = obter_confiancas(
                resultado
            )

            imagem_anotada = resultado.plot()

            desenhar_painel(
                imagem_anotada,
                confiancas,
                tempo_inferencia,
            )

            cv2.imshow(
                "Controle de EPI - Teste YOLO",
                imagem_anotada,
            )

            frames_processados += 1

            tecla = cv2.waitKey(1) & 0xFF

            if tecla in (
                ord("q"),
                27,
            ):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

    if tempos_inferencia:
        media_inferencia = (
            sum(tempos_inferencia)
            / len(tempos_inferencia)
        )

    else:
        media_inferencia = 0.0

    print()
    print("TESTE ENCERRADO")
    print(
        "Frames processados:",
        frames_processados,
    )

    print(
        "Tempo médio por frame:",
        f"{media_inferencia:.2f} ms",
    )


if __name__ == "__main__":
    testar_modelo_camera()