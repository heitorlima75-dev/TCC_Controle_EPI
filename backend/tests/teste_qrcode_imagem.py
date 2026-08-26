from pathlib import Path

import cv2
import qrcode


PASTA_PROJETO = Path(__file__).resolve().parents[2]
PASTA_QRCODES = PASTA_PROJETO / "storage" / "qrcodes"
ARQUIVO_TESTE = PASTA_QRCODES / "teste_qrcode.png"

CONTEUDO_ESPERADO = "COLABORADOR-TESTE-001"


def testar_qrcode_imagem():
    """Gera uma imagem de QR Code e valida seu conteúdo."""

    PASTA_QRCODES.mkdir(parents=True, exist_ok=True)

    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=4,
        )

        qr.add_data(CONTEUDO_ESPERADO)
        qr.make(fit=True)

        imagem_qr = qr.make_image(
            fill_color="black",
            back_color="white",
        )

        imagem_qr.save(ARQUIVO_TESTE)

        print(f"\nQR Code criado em: {ARQUIVO_TESTE}")

        imagem = cv2.imread(str(ARQUIVO_TESTE))

        if imagem is None:
            raise RuntimeError(
                "Não foi possível abrir a imagem do QR Code."
            )

        detector = cv2.QRCodeDetector()
        conteudo_lido, pontos, _ = detector.detectAndDecode(imagem)

        if pontos is None or not conteudo_lido:
            raise RuntimeError(
                "O OpenCV não conseguiu detectar o QR Code."
            )

        assert conteudo_lido == CONTEUDO_ESPERADO

        print("\nTESTE APROVADO")
        print(f"Conteúdo esperado: {CONTEUDO_ESPERADO}")
        print(f"Conteúdo lido: {conteudo_lido}")

    except Exception as erro:
        print("\nTESTE REPROVADO")
        print(f"Erro: {erro}")
        raise

    finally:
        if ARQUIVO_TESTE.exists():
            ARQUIVO_TESTE.unlink()
            print("Imagem temporária removida.")


if __name__ == "__main__":
    testar_qrcode_imagem()