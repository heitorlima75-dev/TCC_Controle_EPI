import cv2

from backend.app.banco import buscar_colaborador_por_qr


def criar_detector_qrcode():
    """Cria e devolve o detector de QR Code do OpenCV."""

    return cv2.QRCodeDetector()


def ler_qrcode_no_frame(frame, detector=None):
    """
    Procura e lê um QR Code em um frame da câmera.

    Retorna:
        dict:
            codigo_qr: conteúdo encontrado ou None.
            pontos: coordenadas do QR Code na imagem.
    """

    if frame is None:
        raise ValueError("O frame da câmera não pode ser vazio.")

    if detector is None:
        detector = criar_detector_qrcode()

    codigo_qr, pontos, _ = detector.detectAndDecode(frame)

    codigo_qr = codigo_qr.strip() if codigo_qr else None

    return {
        "codigo_qr": codigo_qr,
        "pontos": pontos,
    }


def identificar_colaborador_no_frame(frame, detector=None):
    """
    Lê um QR Code no frame e procura o colaborador correspondente
    no banco de dados.
    """

    leitura = ler_qrcode_no_frame(
        frame,
        detector,
    )

    codigo_qr = leitura["codigo_qr"]
    pontos = leitura["pontos"]

    # Nenhum QR encontrado
    if codigo_qr is None:
        return {
            "status": "AGUARDANDO_QR",
            "codigo_qr": None,
            "pontos": pontos,
            "colaborador": None,
        }

    # Procura o QR no PostgreSQL
    colaborador = buscar_colaborador_por_qr(
        codigo_qr
    )

    # QR existe fisicamente, mas não pertence
    # a nenhum colaborador ativo.
    if colaborador is None:
        return {
            "status": "NAO_CADASTRADO",
            "codigo_qr": codigo_qr,
            "pontos": pontos,
            "colaborador": None,
        }

    # Colaborador identificado
    return {
        "status": "IDENTIFICADO",
        "codigo_qr": codigo_qr,
        "pontos": pontos,
        "colaborador": colaborador,
    }