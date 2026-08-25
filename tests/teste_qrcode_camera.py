import os
from pathlib import Path

import cv2
from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parent.parent
load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
CONTEUDO_ESPERADO = "COLABORADOR-TESTE-001"


def testar_qrcode_camera():
    camera = cv2.VideoCapture(CAMERA_INDEX)
    detector = cv2.QRCodeDetector()

    conteudo_lido = None

    if not camera.isOpened():
        raise RuntimeError(
            f"Não foi possível abrir a câmera de índice {CAMERA_INDEX}."
        )

    print("\nTESTE INICIADO")
    print("Mostre o QR Code de teste para a câmera.")
    print("Pressione Q para encerrar.")

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                raise RuntimeError("Não foi possível capturar a imagem.")

            conteudo, pontos, _ = detector.detectAndDecode(frame)

            if pontos is not None:
                pontos = pontos.astype(int).reshape(-1, 2)

                cv2.polylines(
                    frame,
                    [pontos],
                    True,
                    (0, 255, 0),
                    3,
                )

            if conteudo:
                conteudo_lido = conteudo

                cv2.putText(
                    frame,
                    f"QR lido: {conteudo}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2,
                )

                cv2.imshow("Teste QR Code pela camera", frame)
                cv2.waitKey(1500)
                break

            cv2.putText(
                frame,
                "Mostre o QR Code - Q para sair",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )

            cv2.imshow("Teste QR Code pela camera", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()
        print("Câmera encerrada corretamente.")

    if conteudo_lido is None:
        raise RuntimeError("O teste foi encerrado sem ler um QR Code.")

    if conteudo_lido != CONTEUDO_ESPERADO:
        raise AssertionError(
            "O conteúdo lido é diferente do conteúdo esperado.\n"
            f"Esperado: {CONTEUDO_ESPERADO}\n"
            f"Lido: {conteudo_lido}"
        )

    print("\nTESTE APROVADO")
    print(f"Conteúdo esperado: {CONTEUDO_ESPERADO}")
    print(f"Conteúdo lido: {conteudo_lido}")


if __name__ == "__main__":
    testar_qrcode_camera()