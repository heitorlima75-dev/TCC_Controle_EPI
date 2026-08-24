import os
from pathlib import Path

import cv2
from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parent.parent
load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))


def testar_camera():
    camera = cv2.VideoCapture(CAMERA_INDEX)

    if not camera.isOpened():
        raise RuntimeError(
            f"Não foi possível abrir a câmera de índice {CAMERA_INDEX}."
        )

    print("\nTESTE INICIADO")
    print(f"Câmera {CAMERA_INDEX} aberta com sucesso.")
    print("Pressione Q na janela da câmera para encerrar.")

    frames_lidos = 0

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                raise RuntimeError("Não foi possível capturar a imagem.")

            frames_lidos += 1

            cv2.putText(
                frame,
                "Teste da webcam - pressione Q para sair",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )

            cv2.imshow("Teste da camera", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        print("\nTESTE APROVADO")
        print(f"Quantidade de frames capturados: {frames_lidos}")

    finally:
        camera.release()
        cv2.destroyAllWindows()
        print("Câmera encerrada corretamente.")


if __name__ == "__main__":
    testar_camera()