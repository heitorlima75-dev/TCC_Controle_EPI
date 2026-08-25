import sys
from pathlib import Path

import cv2


PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from app.gerador_qrcode import gerar_codigo_qr, gerar_imagem_qrcode


MATRICULA_TESTE = "GERADOR-TESTE-001"


def testar_gerador_qrcode():
    caminho_imagem = None

    try:
        primeiro_codigo = gerar_codigo_qr()
        segundo_codigo = gerar_codigo_qr()

        assert primeiro_codigo.startswith("EPI-")
        assert segundo_codigo.startswith("EPI-")
        assert primeiro_codigo != segundo_codigo
        assert len(primeiro_codigo) <= 100

        caminho_imagem = gerar_imagem_qrcode(
            codigo_qr=primeiro_codigo,
            matricula=MATRICULA_TESTE,
        )

        assert caminho_imagem.exists()
        assert caminho_imagem.suffix == ".png"

        imagem = cv2.imread(str(caminho_imagem))

        if imagem is None:
            raise RuntimeError("Não foi possível abrir a imagem gerada.")

        detector = cv2.QRCodeDetector()
        conteudo_lido, pontos, _ = detector.detectAndDecode(imagem)

        assert pontos is not None
        assert conteudo_lido == primeiro_codigo

        print("\nTESTE APROVADO")
        print("Dois códigos exclusivos foram gerados.")
        print("A imagem foi criada e lida corretamente.")
        print(f"Código lido: {conteudo_lido}")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if caminho_imagem is not None and caminho_imagem.exists():
            caminho_imagem.unlink()
            print("Imagem temporária removida.")


if __name__ == "__main__":
    testar_gerador_qrcode()