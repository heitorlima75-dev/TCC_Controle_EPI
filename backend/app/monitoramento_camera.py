"""Cliente local: QR Code, verificação de EPI e registro pela API."""

import os
from pathlib import Path
from time import monotonic

import cv2
from dotenv import load_dotenv
from ultralytics import YOLO

from backend.app.cliente_api import registrar_acesso_api, validar_qrcode_api
from backend.app.leitor_qrcode import criar_detector_qrcode, ler_qrcode_no_frame


PASTA_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(PASTA_PROJETO / ".env")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
CAMINHO_MODELO = (
    PASTA_PROJETO / "vision" / "modelos"
    / "controle_epi_yolo26n_webcam_v3_best.pt"
)

CONFIANCA_INFERENCIA = 0.25
CONFIANCA_PESSOA = 0.50
CONFIANCA_EPI = 0.60
CONFIANCA_AUSENCIA = 0.25
FRAMES_CONFIRMAR = 5
PRAZO_VERIFICACAO = 10.0
TEMPO_REARMAR_QR = 1.5


def abrir_camera(indice):
    camera = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
    if camera.isOpened():
        return camera
    camera.release()
    return cv2.VideoCapture(indice)


def avaliar_epis(modelo, frame):
    """Aceita apenas uma pessoa e EPIs associados à sua região da cabeça."""
    resultado = modelo.predict(
        source=frame,
        conf=CONFIANCA_INFERENCIA,
        imgsz=640,
        device="cpu",
        verbose=False,
    )[0]
    imagem = resultado.plot()
    deteccoes = []

    if resultado.boxes is not None:
        for caixa in resultado.boxes:
            deteccoes.append(
                (
                    resultado.names[int(caixa.cls.item())],
                    float(caixa.conf.item()),
                    [float(valor) for valor in caixa.xyxy[0].tolist()],
                )
            )

    pessoas = [
        (confianca, coordenadas)
        for nome, confianca, coordenadas in deteccoes
        if nome == "pessoa"
    ]
    if len(pessoas) != 1 or pessoas[0][0] < CONFIANCA_PESSOA:
        return imagem, False, False, None, None, "Mostre apenas uma pessoa"

    x1, y1, x2, y2 = pessoas[0][1]
    altura = y2 - y1
    if altura <= 0:
        return imagem, False, False, None, None, "Pessoa fora de quadro"

    confiancas = {
        "capacete": 0.0,
        "sem_capacete": 0.0,
        "oculos_protecao": 0.0,
        "sem_oculos": 0.0,
    }
    for nome, confianca, (cx1, cy1, cx2, cy2) in deteccoes:
        if nome not in confiancas:
            continue
        centro_x = (cx1 + cx2) / 2
        centro_y = (cy1 + cy2) / 2
        limite_y = y1 + altura * (0.65 if "oculos" in nome else 0.55)
        if x1 <= centro_x <= x2 and y1 <= centro_y <= limite_y:
            confiancas[nome] = max(confiancas[nome], confianca)

    capacete_ok = (
        confiancas["capacete"] >= CONFIANCA_EPI
        and confiancas["sem_capacete"] < CONFIANCA_AUSENCIA
    )
    oculos_ok = (
        confiancas["oculos_protecao"] >= CONFIANCA_EPI
        and confiancas["sem_oculos"] < CONFIANCA_AUSENCIA
    )

    return (
        imagem,
        capacete_ok,
        oculos_ok,
        confiancas["capacete"] if capacete_ok else None,
        confiancas["oculos_protecao"] if oculos_ok else None,
        "Capacete e oculos OK" if capacete_ok and oculos_ok
        else "Ajuste os EPIs e olhe para a camera",
    )


def desenhar_status(frame, texto, cor):
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 75), (20, 20, 20), -1)
    cv2.putText(
        frame, texto[:65], (15, 44), cv2.FONT_HERSHEY_SIMPLEX,
        0.65, cor, 2, cv2.LINE_AA,
    )


def executar_monitoramento():
    if not CAMINHO_MODELO.is_file():
        raise FileNotFoundError(f"Modelo não encontrado: {CAMINHO_MODELO}")

    modelo = YOLO(str(CAMINHO_MODELO))
    camera = abrir_camera(CAMERA_INDEX)
    if not camera.isOpened():
        raise RuntimeError(f"Não foi possível abrir a câmera {CAMERA_INDEX}.")

    detector_qr = criar_detector_qrcode()
    codigo_ativo = None
    validacao = None
    concluido = False
    inicio_verificacao = None
    ultimo_qr_visto = 0.0
    momento_conclusao = 0.0
    confirmacoes = 0
    status_final = "Aguardando QR Code"
    cor_final = (0, 255, 255)

    print(f"Modelo carregado: {CAMINHO_MODELO.name}")
    print("Apresente o QR Code e depois mostre os EPIs. Q para sair.")

    try:
        while True:
            sucesso, frame = camera.read()
            if not sucesso:
                raise RuntimeError("Não foi possível capturar a imagem da câmera.")

            agora = monotonic()
            leitura = ler_qrcode_no_frame(frame, detector_qr)
            codigo_lido = leitura["codigo_qr"]

            # Após a retirada do cartão, um novo QR pode iniciar outra tentativa.
            if codigo_lido:
                ultimo_qr_visto = agora

            if (
                concluido and not codigo_lido
                and agora - ultimo_qr_visto >= TEMPO_REARMAR_QR
                and agora - momento_conclusao >= 3.0
            ):
                codigo_ativo = None
                validacao = None
                concluido = False
                status_final = "Aguardando QR Code"
                cor_final = (0, 255, 255)

            if codigo_lido and codigo_lido != codigo_ativo:
                codigo_ativo = codigo_lido
                validacao = None
                concluido = False
                confirmacoes = 0
                inicio_verificacao = None

            if (
                codigo_ativo
                and validacao is None
                and not concluido
            ):
                try:
                    validacao = validar_qrcode_api(
                        codigo_ativo
                    )

                except ValueError as erro:
                    validacao = {
                        "status": "QR_INVALIDO",
                        "mensagem": str(erro),
                    }

                if (
                    validacao.get("status")
                    == "IDENTIFICADO"
                ):
                    inicio_verificacao = agora

                    colaborador = (
                        validacao.get("colaborador")
                        or {}
                    )

                    colaborador_id = (
                        colaborador.get("id")
                        or validacao.get(
                            "colaborador_id"
                        )
                        or "Não informado"
                    )

                    nome = (
                        colaborador.get("nome")
                        or validacao.get("nome")
                        or "Não informado"
                    )

                    matricula = (
                        colaborador.get("matricula")
                        or validacao.get("matricula")
                        or "Não informada"
                    )

                    setor = (
                        colaborador.get("setor")
                        or validacao.get("setor")
                        or "Não informado"
                    )

                    funcao = (
                        colaborador.get("funcao")
                        or validacao.get("funcao")
                        or "Não informada"
                    )

                    print()
                    print("=" * 60)
                    print("QR CODE VALIDADO")
                    print(
                        "ID do colaborador: "
                        f"{colaborador_id}"
                    )
                    print(f"Nome: {nome}")
                    print(f"Matrícula: {matricula}")
                    print(f"Setor: {setor}")
                    print(f"Função: {funcao}")
                    print(
                        "Iniciando verificação de "
                        "capacete e óculos..."
                    )
                    print("=" * 60)

                else:
                    status_final = validacao.get(
                        "mensagem",
                        "QR não autorizado",
                    )

                    cor_final = (0, 0, 255)
                    concluido = True
                    momento_conclusao = agora

                    print(status_final)

            imagem = frame
            texto = status_final if concluido else "Aguardando QR Code"
            cor = cor_final if concluido else (0, 255, 255)

            if validacao and validacao.get("status") == "IDENTIFICADO" and not concluido:
                try:
                    (
                        imagem, capacete_ok, oculos_ok,
                        confianca_capacete, confianca_oculos, mensagem,
                    ) = avaliar_epis(modelo, frame)
                except Exception as erro:
                    # Falha de inferência jamais libera a passagem.
                    print(f"Falha ao analisar EPI: {erro}")
                    imagem = frame
                    capacete_ok = oculos_ok = False
                    confianca_capacete = confianca_oculos = None
                    mensagem = "Falha na leitura de EPI"

                confirmacoes = confirmacoes + 1 if capacete_ok and oculos_ok else 0
                tempo = agora - inicio_verificacao
                aprovado = confirmacoes >= FRAMES_CONFIRMAR
                encerrado = aprovado or tempo >= PRAZO_VERIFICACAO

                if encerrado:
                    # Um frame isolado nunca pode aprovar os dois EPIs.
                    if not aprovado and capacete_ok and oculos_ok:
                        capacete_ok = oculos_ok = False
                        confianca_capacete = confianca_oculos = None

                    try:
                        resposta = registrar_acesso_api(
                            codigo_qr=codigo_ativo,
                            capacete_detectado=bool(capacete_ok),
                            oculos_detectado=bool(oculos_ok),
                            confianca_capacete=confianca_capacete,
                            confianca_oculos=confianca_oculos,
                        )
                    except ValueError as erro:
                        resposta = {
                            "status": "FALHA_REGISTRO",
                            "mensagem": str(erro),
                        }

                    registro = resposta.get("registro") or {}
                    if (
                        resposta.get("status") == "ACESSO_REGISTRADO"
                        and registro.get("resultado") in {"LIBERADO", "NEGADO"}
                    ):
                        resultado = registro["resultado"]
                        status_final = (
                            f"{resultado}: {resposta.get('mensagem', '')}"
                        )
                        cor_final = (
                            (0, 220, 0) if resultado == "LIBERADO"
                            else (0, 0, 255)
                        )
                    else:
                        status_final = "Falha no registro: acesso bloqueado"
                        cor_final = (0, 0, 255)

                    print(status_final)
                    concluido = True  # Evita vários POSTs para o mesmo QR.
                    momento_conclusao = agora
                    texto, cor = status_final, cor_final
                else:
                    texto = (
                        f"{mensagem} "
                        f"({max(0, PRAZO_VERIFICACAO - tempo):.0f}s)"
                    )
                    cor = (0, 255, 255)

            desenhar_status(imagem, texto, cor)
            cv2.imshow("Monitoramento de acesso", imagem)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    executar_monitoramento()