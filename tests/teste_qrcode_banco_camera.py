import os
import sys
from pathlib import Path

import cv2
from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))
load_dotenv(PASTA_PROJETO / ".env")

from app.banco import (
    buscar_colaborador_por_qr,
    cadastrar_colaborador,
    conectar,
)


CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))

MATRICULA_TESTE = "CAMERA-QR-TESTE-001"
CODIGO_QR_TESTE = "COLABORADOR-TESTE-001"


def limpar_dados_teste():
    conexao = conectar()

    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM registros_acesso
                WHERE colaborador_id IN (
                    SELECT id
                    FROM colaboradores
                    WHERE matricula = %s
                );
                """,
                (MATRICULA_TESTE,),
            )

            cursor.execute(
                """
                DELETE FROM colaboradores
                WHERE matricula = %s;
                """,
                (MATRICULA_TESTE,),
            )

        conexao.commit()

    finally:
        conexao.close()


def testar_qrcode_banco_camera():
    camera = None
    colaborador_identificado = None

    limpar_dados_teste()

    try:
        cadastrar_colaborador(
            nome="Colaborador Teste Câmera",
            matricula=MATRICULA_TESTE,
            setor="Automação",
            funcao="Técnico",
            codigo_qr=CODIGO_QR_TESTE,
        )

        camera = cv2.VideoCapture(CAMERA_INDEX)
        detector = cv2.QRCodeDetector()

        if not camera.isOpened():
            raise RuntimeError(
                f"Não foi possível abrir a câmera {CAMERA_INDEX}."
            )

        print("\nTESTE INICIADO")
        print("Mostre o QR Code COLABORADOR-TESTE-001 para a câmera.")
        print("Pressione Q para encerrar.")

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
                colaborador = buscar_colaborador_por_qr(conteudo)

                if colaborador:
                    colaborador_identificado = colaborador

                    cv2.putText(
                        frame,
                        f"Identificado: {colaborador['nome']}",
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2,
                    )

                    cv2.imshow("Teste QR Code e banco", frame)
                    cv2.waitKey(1500)
                    break

                cv2.putText(
                    frame,
                    "QR Code nao cadastrado",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )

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

            cv2.imshow("Teste QR Code e banco", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        if colaborador_identificado is None:
            raise RuntimeError(
                "O teste terminou sem identificar um colaborador."
            )

        assert colaborador_identificado["matricula"] == MATRICULA_TESTE
        assert colaborador_identificado["codigo_qr"] == CODIGO_QR_TESTE

        print("\nTESTE APROVADO")
        print("QR Code lido pela webcam.")
        print("Colaborador localizado no PostgreSQL.")
        print(f"Nome: {colaborador_identificado['nome']}")
        print(f"Matrícula: {colaborador_identificado['matricula']}")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()
        limpar_dados_teste()

        print("Câmera encerrada.")
        print("Colaborador temporário removido.")


if __name__ == "__main__":
    testar_qrcode_banco_camera()