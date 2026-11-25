import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def pasta_da_estacao():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent


PASTA_ESTACAO = pasta_da_estacao()

load_dotenv(PASTA_ESTACAO / ".env", override=True)

from backend.app import monitoramento_camera  # noqa: E402


def main():
    modelo = (
        PASTA_ESTACAO
        / "vision"
        / "modelos"
        / "controle_epi_yolo26n_webcam_v5_capacete_sombra_best.pt"
    )

    if not modelo.is_file():
        raise FileNotFoundError(
            f"Modelo v5 não encontrado: {modelo}"
        )

    monitoramento_camera.CAMINHO_MODELO = modelo
    monitoramento_camera.CAMERA_INDEX = int(
        os.getenv("CAMERA_INDEX", "0")
    )

    print(f"API: {os.getenv('API_BASE_URL', 'não configurada')}")
    print(f"Modelo: {modelo.name}")

    monitoramento_camera.executar_monitoramento()


if __name__ == "__main__":
    main()