"""Cliente local: QR Code, verificação de EPI e registro pela API."""

import json
import os
import ssl
from pathlib import Path
from time import monotonic

import cv2
import paho.mqtt.publish as publish
import numpy as np
from dotenv import load_dotenv
from ultralytics import YOLO

from backend.app.cliente_api import (
    registrar_acesso_api,
    validar_qrcode_api,
)
from backend.app.leitor_qrcode import (
    criar_detector_qrcode,
    ler_qrcode_no_frame,
)


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(
    PASTA_PROJETO / ".env"
)

CAMERA_INDEX = int(
    os.getenv(
        "CAMERA_INDEX",
        "0",
    )
)

CAMINHO_MODELO = (
    PASTA_PROJETO
    / "vision"
    / "modelos"
    / "controle_epi_yolo26n_webcam_v5_capacete_sombra_best.pt"
)


# ============================================================
# PARÂMETROS DA DETECÇÃO
# ============================================================

CONFIANCA_INFERENCIA = 0.25
CONFIANCA_PESSOA = 0.50
CONFIANCA_EPI = 0.60
CONFIANCA_AUSENCIA = 0.25

FRAMES_CONFIRMAR = 5
PRAZO_VERIFICACAO = 10.0
TEMPO_REARMAR_QR = 1.5


# ============================================================
# PARÂMETROS DA CORREÇÃO DE ILUMINAÇÃO
# ============================================================

LIMIAR_BRILHO = 110.0
GAMMA_MINIMO = 1.05
GAMMA_MAXIMO = 1.60


# ============================================================
# ABERTURA DA CÂMERA
# ============================================================

def abrir_camera(indice):
    """Abre a webcam no Windows usando primeiro o DirectShow."""

    camera = cv2.VideoCapture(
        indice,
        cv2.CAP_DSHOW,
    )

    backend = "DirectShow"

    if not camera.isOpened():
        camera.release()
        camera = cv2.VideoCapture(indice)
        backend = "Automático"

    if not camera.isOpened():
        raise RuntimeError(
            f"Não foi possível abrir a câmera {indice}."
        )

    camera.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        1280,
    )

    camera.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        720,
    )

    print(f"Câmera aberta usando: {backend}")

    return camera

# ============================================================
# CORREÇÃO AUTOMÁTICA DE ILUMINAÇÃO
# ============================================================

def corrigir_iluminacao(frame):
    """
    Clareia moderadamente a imagem quando a região
    central, onde a pessoa deve ficar, está escura.
    """

    imagem_cinza = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY,
    )

    altura, largura = imagem_cinza.shape

    regiao_central = imagem_cinza[
        int(altura * 0.15):int(altura * 0.90),
        int(largura * 0.25):int(largura * 0.75),
    ]

    if regiao_central.size == 0:
        return frame

    brilho_medio = float(
        regiao_central.mean()
    )

    # Não altera a imagem quando ela já está
    # suficientemente iluminada.
    if brilho_medio >= LIMIAR_BRILHO:
        return frame

    gamma = float(
        np.interp(
            brilho_medio,
            [
                35.0,
                LIMIAR_BRILHO,
            ],
            [
                GAMMA_MAXIMO,
                GAMMA_MINIMO,
            ],
        )
    )

    tabela = np.array(
        [
            (
                (valor / 255.0)
                ** (1.0 / gamma)
            ) * 255
            for valor in range(256)
        ],
        dtype=np.uint8,
    )

    return cv2.LUT(
        frame,
        tabela,
    )


# ============================================================
# VERIFICAÇÃO DOS EPIS
# ============================================================

def avaliar_epis(modelo, frame):
    """
    Aceita apenas uma pessoa e associa os EPIs
    à região superior dessa pessoa.
    """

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
            nome = resultado.names[
                int(caixa.cls.item())
            ]

            confianca = float(
                caixa.conf.item()
            )

            coordenadas = [
                float(valor)
                for valor
                in caixa.xyxy[0].tolist()
            ]

            deteccoes.append(
                (
                    nome,
                    confianca,
                    coordenadas,
                )
            )

    pessoas = [
        (
            confianca,
            coordenadas,
        )
        for nome, confianca, coordenadas
        in deteccoes
        if nome == "pessoa"
    ]

    if (
        len(pessoas) != 1
        or pessoas[0][0] < CONFIANCA_PESSOA
    ):
        return (
            imagem,
            False,
            False,
            None,
            None,
            "Mostre apenas uma pessoa",
        )

    x1, y1, x2, y2 = pessoas[0][1]
    altura = y2 - y1

    if altura <= 0:
        return (
            imagem,
            False,
            False,
            None,
            None,
            "Pessoa fora de quadro",
        )

    confiancas = {
        "capacete": 0.0,
        "sem_capacete": 0.0,
        "oculos_protecao": 0.0,
        "sem_oculos": 0.0,
    }

    for (
        nome,
        confianca,
        coordenadas,
    ) in deteccoes:
        if nome not in confiancas:
            continue

        cx1, cy1, cx2, cy2 = coordenadas

        centro_x = (
            cx1 + cx2
        ) / 2

        centro_y = (
            cy1 + cy2
        ) / 2

        limite_y = y1 + altura * (
            0.65
            if "oculos" in nome
            else 0.55
        )

        pertence_a_pessoa = (
            x1 <= centro_x <= x2
            and y1 <= centro_y <= limite_y
        )

        if pertence_a_pessoa:
            confiancas[nome] = max(
                confiancas[nome],
                confianca,
            )

    capacete_ok = (
        confiancas["capacete"]
        >= CONFIANCA_EPI
        and confiancas["sem_capacete"]
        < CONFIANCA_AUSENCIA
    )

    oculos_ok = (
        confiancas["oculos_protecao"]
        >= CONFIANCA_EPI
        and confiancas["sem_oculos"]
        < CONFIANCA_AUSENCIA
    )

    if capacete_ok and oculos_ok:
        mensagem = "Capacete e óculos OK"

    else:
        mensagem = (
            "Ajuste os EPIs e olhe para a câmera"
        )

    confianca_capacete = (
        confiancas["capacete"]
        if capacete_ok
        else None
    )

    confianca_oculos = (
        confiancas["oculos_protecao"]
        if oculos_ok
        else None
    )

    return (
        imagem,
        capacete_ok,
        oculos_ok,
        confianca_capacete,
        confianca_oculos,
        mensagem,
    )


# ============================================================
# TEXTO EXIBIDO NA JANELA
# ============================================================

def desenhar_status(
    frame,
    texto,
    cor,
    colaborador=None,
):
    altura_painel = 130 if colaborador else 75

    cv2.rectangle(
        frame,
        (0, 0),
        (
            frame.shape[1],
            altura_painel,
        ),
        (
            20,
            20,
            20,
        ),
        -1,
    )

    cv2.putText(
        frame,
        texto[:65],
        (
            15,
            44,
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        cor,
        2,
        cv2.LINE_AA,
    )

    if colaborador:
        nome = str(colaborador["nome"])
        identificador = str(colaborador["id"])

        cv2.putText(
            frame,
            f"Colaborador: {nome}"[:55],
            (15, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            frame,
            f"ID: {identificador}"[:55],
            (15, 112),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )


# ============================================================
# PUBLICAÇÃO MQTT APÓS O REGISTRO NA API
# ============================================================

def _variavel_obrigatoria(nome):
    valor = os.getenv(nome, "").strip()

    if not valor:
        raise ValueError(f"{nome} não foi configurado no .env.")

    return valor


def publicar_resultado_mqtt(resultado, registro_id):
    """Envia uma decisão registrada, sem reter o comando no broker."""

    if resultado not in {"LIBERADO", "NEGADO"}:
        raise ValueError("Resultado de acesso inválido para publicação MQTT.")

    if registro_id is None:
        raise ValueError("A API não informou o ID do registro de acesso.")

    broker = _variavel_obrigatoria("MQTT_BROKER")
    usuario = _variavel_obrigatoria("MQTT_USERNAME")
    senha = _variavel_obrigatoria("MQTT_PASSWORD")
    topico = _variavel_obrigatoria("MQTT_TOPIC_COMANDO")

    porta = int(os.getenv("MQTT_PORT", "8883"))
    qos = int(os.getenv("MQTT_QOS", "1"))

    payload = json.dumps(
        {
            "resultado": resultado,
            "registro_id": registro_id,
            "origem": "monitoramento_camera",
        },
        ensure_ascii=False,
    )

    publish.single(
        topic=topico,
        payload=payload,
        qos=qos,
        retain=False,
        hostname=broker,
        port=porta,
        keepalive=60,
        auth={
            "username": usuario,
            "password": senha,
        },
        tls=ssl.create_default_context(),
    )

    return topico


# ============================================================
# MONITORAMENTO PRINCIPAL
# ============================================================

def executar_monitoramento():
    if not CAMINHO_MODELO.is_file():
        raise FileNotFoundError(
            "Modelo não encontrado: "
            f"{CAMINHO_MODELO}"
        )

    modelo = YOLO(
        str(CAMINHO_MODELO)
    )

    camera = abrir_camera(
        CAMERA_INDEX
    )

    detector_qr = criar_detector_qrcode()

    codigo_ativo = None
    validacao = None
    colaborador_em_tela = None
    concluido = False
    inicio_verificacao = None
    ultimo_qr_visto = 0.0
    momento_conclusao = 0.0
    confirmacoes = 0

    status_final = (
        "Aguardando QR Code"
    )

    cor_final = (
        0,
        255,
        255,
    )

    print(
        "Modelo carregado: "
        f"{CAMINHO_MODELO.name}"
    )

    print(
        "Apresente o QR Code e depois "
        "mostre os EPIs. Q para sair."
    )

    try:
        while True:
            sucesso, frame = camera.read()

            if not sucesso:
                raise RuntimeError(
                    "Não foi possível capturar "
                    "a imagem da câmera."
                )

            # A imagem corrigida será utilizada
            # pelo QR Code, pelo YOLO e pela janela.
            frame = corrigir_iluminacao(
                frame
            )

            agora = monotonic()

            leitura = ler_qrcode_no_frame(
                frame,
                detector_qr,
            )

            codigo_lido = leitura[
                "codigo_qr"
            ]

            if codigo_lido:
                ultimo_qr_visto = agora

            # Rearma o sistema depois que o cartão
            # é retirado da câmera.
            if (
                concluido
                and not codigo_lido
                and agora - ultimo_qr_visto
                >= TEMPO_REARMAR_QR
                and agora - momento_conclusao
                >= 3.0
            ):
                codigo_ativo = None
                validacao = None
                colaborador_em_tela = None
                concluido = False
                confirmacoes = 0

                status_final = (
                    "Aguardando QR Code"
                )

                cor_final = (
                    0,
                    255,
                    255,
                )

            if (
                codigo_lido
                and codigo_lido
                != codigo_ativo
            ):
                codigo_ativo = codigo_lido
                validacao = None
                colaborador_em_tela = None
                concluido = False
                confirmacoes = 0
                inicio_verificacao = None

            # Validação do QR Code pela API.
            if (
                codigo_ativo
                and validacao is None
                and not concluido
            ):
                try:
                    validacao = (
                        validar_qrcode_api(
                            codigo_ativo
                        )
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
                        validacao.get(
                            "colaborador"
                        )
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

                    colaborador_em_tela = {
                        "id": colaborador_id,
                        "nome": nome,
                    }

                    matricula = (
                        colaborador.get(
                            "matricula"
                        )
                        or validacao.get(
                            "matricula"
                        )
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

                    print(
                        f"Nome: {nome}"
                    )

                    print(
                        f"Matrícula: {matricula}"
                    )

                    print(
                        f"Setor: {setor}"
                    )

                    print(
                        f"Função: {funcao}"
                    )

                    print(
                        "Iniciando verificação "
                        "de capacete e óculos..."
                    )

                    print("=" * 60)

                else:
                    status_final = (
                        validacao.get(
                            "mensagem",
                            "QR não autorizado",
                        )
                    )

                    cor_final = (
                        0,
                        0,
                        255,
                    )

                    concluido = True
                    momento_conclusao = agora

                    print(
                        status_final
                    )

            imagem = frame

            texto = (
                status_final
                if concluido
                else "Aguardando QR Code"
            )

            cor = (
                cor_final
                if concluido
                else (
                    0,
                    255,
                    255,
                )
            )

            verificando_epis = (
                validacao
                and validacao.get("status")
                == "IDENTIFICADO"
                and not concluido
            )

            if verificando_epis:
                falha_inferencia = False

                try:
                    (
                        imagem,
                        capacete_ok,
                        oculos_ok,
                        confianca_capacete,
                        confianca_oculos,
                        mensagem,
                    ) = avaliar_epis(
                        modelo,
                        frame,
                    )

                except Exception as erro:
                    # A inferência falhou. Não atribuir
                    # ausência de EPI nem registrar acesso.
                    print(
                        "Falha ao analisar EPI: "
                        f"{erro}"
                    )

                    falha_inferencia = True
                    status_final = (
                        "Falha na inferência: acesso bloqueado"
                    )
                    cor_final = (0, 0, 255)
                    concluido = True
                    momento_conclusao = agora

                    imagem = frame
                    capacete_ok = False
                    oculos_ok = False
                    confianca_capacete = None
                    confianca_oculos = None

                    mensagem = (
                        "Falha na leitura de EPI"
                    )

                if capacete_ok and oculos_ok:
                    confirmacoes += 1

                else:
                    confirmacoes = 0

                tempo = (
                    agora
                    - inicio_verificacao
                )

                aprovado = (
                    confirmacoes
                    >= FRAMES_CONFIRMAR
                )

                encerrado = (
                    not falha_inferencia
                    and (
                        aprovado
                        or tempo >= PRAZO_VERIFICACAO
                    )
                )

                if encerrado:
                    # Um frame isolado não pode
                    # aprovar os dois EPIs.
                    if (
                        not aprovado
                        and capacete_ok
                        and oculos_ok
                    ):
                        capacete_ok = False
                        oculos_ok = False
                        confianca_capacete = None
                        confianca_oculos = None

                    try:
                        resposta = (
                            registrar_acesso_api(
                                codigo_qr=(
                                    codigo_ativo
                                ),
                                capacete_detectado=bool(
                                    capacete_ok
                                ),
                                oculos_detectado=bool(
                                    oculos_ok
                                ),
                                confianca_capacete=(
                                    confianca_capacete
                                ),
                                confianca_oculos=(
                                    confianca_oculos
                                ),
                            )
                        )

                    except ValueError as erro:
                        resposta = {
                            "status": (
                                "FALHA_REGISTRO"
                            ),
                            "mensagem": str(erro),
                        }

                    registro = (
                        resposta.get("registro")
                        or {}
                    )

                    registro_valido = (
                        resposta.get("status")
                        == "ACESSO_REGISTRADO"
                        and registro.get("id") is not None
                        and registro.get(
                            "resultado"
                        )
                        in {
                            "LIBERADO",
                            "NEGADO",
                        }
                    )

                    if registro_valido:
                        resultado = registro[
                            "resultado"
                        ]

                        status_final = (
                            f"{resultado}: "
                            f"{resposta.get('mensagem', '')}"
                        )

                        if resultado == "LIBERADO":
                            cor_final = (
                                0,
                                220,
                                0,
                            )

                        else:
                            cor_final = (
                                0,
                                0,
                                255,
                            )

                        try:
                            topico = publicar_resultado_mqtt(
                                resultado=resultado,
                                registro_id=registro["id"],
                            )

                            print(
                                f"MQTT publicado: {resultado} "
                                f"(registro {registro['id']}, "
                                f"tópico {topico})."
                            )

                        except Exception as erro:
                            print(
                                "Falha ao publicar no MQTT: "
                                f"{erro}"
                            )

                            if resultado == "LIBERADO":
                                status_final = (
                                    "Acesso físico não liberado: "
                                    "falha na comunicação MQTT"
                                )

                                cor_final = (
                                    0,
                                    0,
                                    255,
                                )

                    else:
                        status_final = (
                            "Falha no registro: "
                            "acesso bloqueado"
                        )

                        cor_final = (
                            0,
                            0,
                            255,
                        )

                    print(
                        status_final
                    )

                    concluido = True
                    momento_conclusao = agora
                    texto = status_final
                    cor = cor_final

                else:
                    if falha_inferencia:
                        texto = status_final
                        cor = cor_final

                    else:
                        tempo_restante = max(
                            0,
                            PRAZO_VERIFICACAO
                            - tempo,
                        )

                        texto = (
                            f"{mensagem} "
                            f"({tempo_restante:.0f}s)"
                        )

                        cor = (
                            0,
                            255,
                            255,
                        )

            desenhar_status(
                imagem,
                texto,
                cor,
                colaborador_em_tela,
            )

            cv2.imshow(
                "Monitoramento de acesso",
                imagem,
            )

            tecla = (
                cv2.waitKey(1)
                & 0xFF
            )

            if tecla in (
                ord("q"),
                27,
            ):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    executar_monitoramento()
