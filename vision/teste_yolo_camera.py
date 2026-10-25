import cv2
from ultralytics import YOLO


# ============================================================
# CONFIGURAÇÕES
# ============================================================

CAMERA_INDEX = 0
CAMINHO_MODELO = "yolo26n.pt"
CONFIANCA_MINIMA = 0.40
TAMANHO_IMAGEM = 480
DISPOSITIVO = "cpu"


# ============================================================
# TESTE DO YOLO COM A CÂMERA
# ============================================================

def testar_yolo_camera():
    """Executa o modelo YOLO utilizando a webcam."""

    print("Carregando o modelo YOLO...")

    modelo = YOLO(CAMINHO_MODELO)

    print("Modelo carregado com sucesso.")
    print(f"Abrindo a câmera {CAMERA_INDEX}...")

    camera = cv2.VideoCapture(CAMERA_INDEX)

    if not camera.isOpened():
        raise RuntimeError(
            f"Não foi possível abrir a câmera "
            f"{CAMERA_INDEX}."
        )

    quantidade_frames = 0
    tempos_inferencia = []

    print("Câmera aberta com sucesso.")
    print("Pressione Q ou ESC para encerrar.")

    try:
        while True:
            leitura_realizada, frame = camera.read()

            if not leitura_realizada:
                raise RuntimeError(
                    "Não foi possível capturar a imagem "
                    "da câmera."
                )

            resultados = modelo.predict(
                source=frame,
                conf=CONFIANCA_MINIMA,
                imgsz=TAMANHO_IMAGEM,
                device=DISPOSITIVO,
                verbose=False,
            )

            resultado = resultados[0]

            frame_anotado = resultado.plot()

            tempo_inferencia = resultado.speed.get(
                "inference",
                0,
            )

            tempos_inferencia.append(
                tempo_inferencia
            )

            quantidade_frames += 1

            cv2.putText(
                frame_anotado,
                "Pressione Q para sair",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )

            cv2.imshow(
                "Teste YOLO - Controle de EPI",
                frame_anotado,
            )

            tecla = cv2.waitKey(1) & 0xFF

            if tecla in (ord("q"), 27):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

    if quantidade_frames == 0:
        raise RuntimeError(
            "Nenhum frame foi processado."
        )

    tempo_medio = sum(
        tempos_inferencia
    ) / len(tempos_inferencia)

    print()
    print("TESTE APROVADO")
    print(
        f"Frames processados: {quantidade_frames}"
    )
    print(
        f"Tempo médio de inferência: "
        f"{tempo_medio:.2f} ms"
    )
    print(
        "Câmera e YOLO funcionando corretamente."
    )


if __name__ == "__main__":
    testar_yolo_camera()