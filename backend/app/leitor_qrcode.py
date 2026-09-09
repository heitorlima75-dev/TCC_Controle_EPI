import cv2

from backend.app.banco import buscar_colaborador_por_qr


STATUS_AGUARDANDO_QR = "AGUARDANDO_QR"
STATUS_NAO_CADASTRADO = "NAO_CADASTRADO"
STATUS_IDENTIFICADO = "IDENTIFICADO"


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
        raise ValueError(
            "O frame da câmera não pode ser vazio."
        )

    if not hasattr(frame, "size") or frame.size == 0:
        raise ValueError(
            "O frame da câmera não possui uma imagem válida."
        )

    if detector is None:
        detector = criar_detector_qrcode()

    try:
        codigo_qr, pontos, _ = detector.detectAndDecode(
            frame
        )

    except cv2.error as erro:
        raise RuntimeError(
            "O OpenCV não conseguiu processar o frame."
        ) from erro

    codigo_qr = codigo_qr.strip() if codigo_qr else None

    if codigo_qr == "":
        codigo_qr = None

    return {
        "codigo_qr": codigo_qr,
        "pontos": pontos,
    }


def identificar_colaborador_por_codigo(
    codigo_qr,
    pontos=None,
):
    """
    Consulta o colaborador correspondente a um código já lido.

    Esta separação permite que a câmera leia todos os frames sem
    consultar o banco em todos eles.
    """

    codigo_qr = codigo_qr.strip() if codigo_qr else None

    if not codigo_qr:
        return {
            "status": STATUS_AGUARDANDO_QR,
            "mensagem": "Aguardando apresentação do QR Code.",
            "codigo_qr": None,
            "qr_valido": None,
            "pontos": pontos,
            "colaborador": None,
        }

    colaborador = buscar_colaborador_por_qr(
        codigo_qr
    )

    if colaborador is None:
        return {
            "status": STATUS_NAO_CADASTRADO,
            "mensagem": (
                "QR Code não cadastrado, cancelado "
                "ou pertencente a um colaborador inativo."
            ),
            "codigo_qr": codigo_qr,
            "qr_valido": False,
            "pontos": pontos,
            "colaborador": None,
        }

    return {
        "status": STATUS_IDENTIFICADO,
        "mensagem": (
            f"Colaborador {colaborador['nome']} identificado."
        ),
        "codigo_qr": codigo_qr,
        "qr_valido": True,
        "pontos": pontos,
        "colaborador": colaborador,
    }


def identificar_colaborador_no_frame(frame, detector=None):
    """
    Lê o QR Code no frame e consulta o banco configurado.

    O banco é definido pelo DB_MODE no arquivo .env.
    """

    leitura = ler_qrcode_no_frame(
        frame=frame,
        detector=detector,
    )

    return identificar_colaborador_por_codigo(
        codigo_qr=leitura["codigo_qr"],
        pontos=leitura["pontos"],
    )