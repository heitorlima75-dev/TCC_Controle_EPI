import cv2

from backend.app.banco import buscar_colaborador_por_qr


def criar_detector_qrcode():
    """Cria e devolve o detector de QR Code do OpenCV."""

    return cv2.QRCodeDetector()


def ler_qrcode_no_frame(frame, detector=None):
    """Procura e lê um QR Code em uma imagem da câmera."""

    if frame is None:
        raise ValueError("O frame da câmera não pode ser vazio.")

    if detector is None:
        detector = criar_detector_qrcode()

    codigo_qr, pontos, _ = detector.detectAndDecode(frame)

    return {
        "codigo_qr": codigo_qr if codigo_qr else None,
        "pontos": pontos,
    }


def identificar_colaborador_no_frame(frame, detector=None):
    """Lê o QR Code e procura o colaborador no banco."""

    leitura = ler_qrcode_no_frame(frame, detector)

    codigo_qr = leitura["codigo_qr"]
    pontos = leitura["pontos"]

    if codigo_qr is None:
        return {
            "status": "AGUARDANDO_QR",
            "codigo_qr": None,
            "pontos": pontos,
            "colaborador": None,
        }

    colaborador = buscar_colaborador_por_qr(codigo_qr)

    if colaborador is None:
        return {
            "status": "NAO_CADASTRADO",
            "codigo_qr": codigo_qr,
            "pontos": pontos,
            "colaborador": None,
        }

    return {
        "status": "IDENTIFICADO",
        "codigo_qr": codigo_qr,
        "pontos": pontos,
        "colaborador": colaborador,
    }