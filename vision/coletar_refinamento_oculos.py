import os
from datetime import datetime
from pathlib import Path

import cv2
from dotenv import load_dotenv


PASTA_VISION = Path(__file__).resolve().parent
load_dotenv(PASTA_VISION.parent / ".env")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
PASTA_DESTINO = (
    PASTA_VISION / "dataset_local" / "refinamento_oculos"
)

CENARIOS = {
    ord("1"): ("sem_oculos", "SEM OCULOS"),
    ord("2"): ("com_oculos", "COM OCULOS"),
}


def coletar():
    camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

    if not camera.isOpened():
        camera.release()
        camera = cv2.VideoCapture(CAMERA_INDEX)

    if not camera.isOpened():
        raise RuntimeError("Não foi possível abrir a câmera.")

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    cenario_atual = None

    print("1: sem óculos | 2: com óculos")
    print("S: salvar uma foto | Q: encerrar")

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                raise RuntimeError("Falha ao capturar imagem.")

            visualizacao = frame.copy()
            descricao = (
                cenario_atual[1]
                if cenario_atual
                else "ESCOLHA 1 OU 2"
            )

            cv2.putText(
                visualizacao,
                f"{descricao} | S: salvar | Q: sair",
                (20, 45),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2,
            )

            cv2.imshow("Refinamento dos oculos", visualizacao)
            tecla = cv2.waitKey(1) & 0xFF

            if tecla in CENARIOS:
                cenario_atual = CENARIOS[tecla]
                print("Cenário:", cenario_atual[1])

            elif tecla == ord("s") and cenario_atual:
                pasta = PASTA_DESTINO / cenario_atual[0]
                pasta.mkdir(parents=True, exist_ok=True)

                nome = datetime.now().strftime(
                    "%Y%m%d_%H%M%S_%f"
                ) + ".jpg"
                arquivo = pasta / nome

                if not cv2.imwrite(str(arquivo), frame):
                    raise RuntimeError("Falha ao salvar a foto.")

                print("Foto salva:", arquivo)

            elif tecla in (ord("q"), 27):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    coletar()