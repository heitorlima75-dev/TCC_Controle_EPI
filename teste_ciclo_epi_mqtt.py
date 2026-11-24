"""
Teste do ciclo:

Webcam -> YOLO -> decisão de EPI -> HiveMQ -> ESP32 -> cancela

Teclas:
    ESPAÇO = envia imediatamente o resultado atual
    R      = prepara um novo teste
    Q      = encerra
"""

import json
import os
import ssl
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from ultralytics import YOLO


# ============================================================
# CAMINHOS E VARIÁVEIS DE AMBIENTE
# ============================================================

RAIZ_PROJETO = Path(__file__).resolve().parent

load_dotenv(
    RAIZ_PROJETO / ".env",
    override=True,
)


MODELO_PADRAO = (
    RAIZ_PROJETO
    / "vision"
    / "modelos"
    / "controle_epi_yolo26n_webcam_v4_bone_best.pt"
)


MODELO = Path(
    os.getenv(
        "YOLO_MODEL_PATH",
        str(MODELO_PADRAO),
    )
).resolve()


CAMERA_INDEX = int(
    os.getenv(
        "CAMERA_INDEX",
        "0",
    )
)


CONFIANCA_MINIMA = float(
    os.getenv(
        "YOLO_CONFIDENCE",
        "0.45",
    )
)


# ============================================================
# PARÂMETROS DA CORREÇÃO DE ILUMINAÇÃO
# ============================================================

LIMIAR_BRILHO = 110.0
GAMMA_MINIMO = 1.05
GAMMA_MAXIMO = 1.60


# ============================================================
# CONFIGURAÇÕES MQTT
# ============================================================

MQTT_BROKER = os.getenv(
    "MQTT_BROKER",
    "",
).strip()


MQTT_PORT = int(
    os.getenv(
        "MQTT_PORT",
        "8883",
    )
)


MQTT_USERNAME = os.getenv(
    "MQTT_USERNAME",
    "",
).strip()


MQTT_PASSWORD = os.getenv(
    "MQTT_PASSWORD",
    "",
).strip()


MQTT_TOPIC = os.getenv(
    "MQTT_TOPIC_COMANDO",
    "tcc/controle_epi/acesso/comando",
).strip()


MQTT_QOS = int(
    os.getenv(
        "MQTT_QOS",
        "1",
    )
)


# Quantidade de quadros iguais antes da publicação automática.
QUADROS_ESTAVEIS = 15


# ============================================================
# VALIDAÇÃO DAS CONFIGURAÇÕES
# ============================================================

def validar_configuracao():
    ausentes = []

    configuracoes = {
        "MQTT_BROKER": MQTT_BROKER,
        "MQTT_USERNAME": MQTT_USERNAME,
        "MQTT_PASSWORD": MQTT_PASSWORD,
        "MQTT_TOPIC_COMANDO": MQTT_TOPIC,
    }

    for nome, valor in configuracoes.items():
        if not valor:
            ausentes.append(nome)

    if ausentes:
        raise RuntimeError(
            "Variáveis ausentes no .env: "
            + ", ".join(ausentes)
        )

    if not MODELO.is_file():
        raise FileNotFoundError(
            "Modelo YOLO não encontrado em: "
            + str(MODELO)
        )


# ============================================================
# CONEXÃO COM O HIVEMQ
# ============================================================

def criar_cliente_mqtt():
    conectado = threading.Event()

    def ao_conectar(
        cliente,
        dados,
        flags,
        motivo,
        propriedades,
    ):
        if motivo == 0:
            print(
                "Conectado ao HiveMQ com sucesso."
            )

            conectado.set()

        else:
            print(
                f"Falha ao conectar ao HiveMQ: {motivo}"
            )

    def ao_desconectar(
        cliente,
        dados,
        flags,
        motivo,
        propriedades,
    ):
        conectado.clear()

        print(
            f"HiveMQ desconectado: {motivo}"
        )

    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=(
            "teste-epi-notebook-"
            + str(int(time.time()))
        ),
    )

    cliente.username_pw_set(
        MQTT_USERNAME,
        MQTT_PASSWORD,
    )

    cliente.tls_set(
        tls_version=ssl.PROTOCOL_TLS_CLIENT
    )

    cliente.on_connect = ao_conectar
    cliente.on_disconnect = ao_desconectar

    print(
        f"Conectando ao HiveMQ: "
        f"{MQTT_BROKER}:{MQTT_PORT}"
    )

    cliente.connect(
        MQTT_BROKER,
        MQTT_PORT,
        keepalive=60,
    )

    cliente.loop_start()

    if not conectado.wait(timeout=15):
        cliente.loop_stop()
        cliente.disconnect()

        raise RuntimeError(
            "O HiveMQ não conectou dentro "
            "de 15 segundos."
        )

    return cliente, conectado


# ============================================================
# LEITURA DAS DETECÇÕES DO YOLO
# ============================================================

def obter_nomes_detectados(
    resultado,
    nomes_classes,
):
    encontrados = set()

    if resultado.boxes is None:
        return encontrados

    classes = resultado.boxes.cls.tolist()
    confiancas = resultado.boxes.conf.tolist()

    for classe, confianca in zip(
        classes,
        confiancas,
    ):
        if float(confianca) >= CONFIANCA_MINIMA:
            nome = nomes_classes[
                int(classe)
            ]

            encontrados.add(
                nome.lower()
            )

    return encontrados


# ============================================================
# DECISÃO DE ACESSO
# ============================================================

def decidir_acesso(deteccoes):
    # Sem uma pessoa, o programa não toma decisão.
    if "pessoa" not in deteccoes:
        return "AGUARDANDO"

    possui_negacao = (
        "sem_capacete" in deteccoes
        or "sem_oculos" in deteccoes
    )

    possui_epis = (
        "capacete" in deteccoes
        and "oculos_protecao" in deteccoes
    )

    if possui_epis and not possui_negacao:
        return "LIBERADO"

    return "NEGADO"


# ============================================================
# PUBLICAÇÃO DO RESULTADO NO HIVEMQ
# ============================================================

def publicar_decisao(
    cliente,
    conectado,
    decisao,
    deteccoes,
):
    if decisao not in {
        "LIBERADO",
        "NEGADO",
    }:
        print(
            "Nenhuma pessoa detectada. "
            "Nada foi publicado."
        )

        return False

    if not conectado.is_set():
        print(
            "HiveMQ desconectado. "
            "Não foi possível publicar."
        )

        return False

    payload = json.dumps(
        {
            "resultado": decisao,
            "origem": "teste_epi_notebook",
            "deteccoes": sorted(deteccoes),
        },
        ensure_ascii=False,
    )

    envio = cliente.publish(
        MQTT_TOPIC,
        payload,
        qos=MQTT_QOS,
        retain=False,
    )

    envio.wait_for_publish(
        timeout=10
    )

    if envio.rc != mqtt.MQTT_ERR_SUCCESS:
        print(
            "Falha ao publicar MQTT. "
            f"Código: {envio.rc}"
        )

        return False

    print()
    print("=" * 60)
    print(f"RESULTADO PUBLICADO: {decisao}")
    print(f"Tópico: {MQTT_TOPIC}")

    print(
        "Detecções: "
        + ", ".join(
            sorted(deteccoes)
        )
    )

    print("=" * 60)
    print()

    return True


# ============================================================
# ABERTURA DA WEBCAM
# ============================================================

def abrir_camera():
    # CAP_DSHOW ajuda a abrir a câmera no Windows.
    camera = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_DSHOW,
    )

    # Segunda tentativa sem CAP_DSHOW.
    if not camera.isOpened():
        camera.release()

        camera = cv2.VideoCapture(
            CAMERA_INDEX
        )

    if not camera.isOpened():
        raise RuntimeError(
            "Não foi possível abrir a câmera "
            f"de índice {CAMERA_INDEX}."
        )

    camera.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        1280,
    )

    camera.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        720,
    )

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
# PROGRAMA PRINCIPAL
# ============================================================

def executar():
    validar_configuracao()

    print(
        f"Carregando modelo YOLO: {MODELO}"
    )

    modelo = YOLO(
        str(MODELO)
    )

    nomes_classes = modelo.names

    cliente, conectado = (
        criar_cliente_mqtt()
    )

    camera = abrir_camera()

    decisao_anterior = "AGUARDANDO"
    repeticoes = 0
    armado = True

    deteccoes_atuais = set()

    print("Câmera iniciada.")

    print(
        "ESPAÇO envia | "
        "R rearma | "
        "Q encerra"
    )

    try:
        while True:
            sucesso, quadro = (
                camera.read()
            )

            if not sucesso:
                print(
                    "Falha ao capturar "
                    "imagem da câmera."
                )

                break

            # A decisão do YOLO e a janela utilizam
            # o mesmo quadro com iluminação corrigida.
            quadro = corrigir_iluminacao(
                quadro
            )

            resultado = modelo.predict(
                source=quadro,
                conf=CONFIANCA_MINIMA,
                imgsz=640,
                verbose=False,
            )[0]

            deteccoes_atuais = (
                obter_nomes_detectados(
                    resultado,
                    nomes_classes,
                )
            )

            decisao = decidir_acesso(
                deteccoes_atuais
            )

            if decisao == decisao_anterior:
                repeticoes += 1

            else:
                decisao_anterior = decisao
                repeticoes = 1

            imagem = resultado.plot()

            cores = {
                "LIBERADO": (0, 200, 0),
                "NEGADO": (0, 0, 255),
                "AGUARDANDO": (0, 215, 255),
            }

            if armado:
                status_armado = "ARMADO"

            else:
                status_armado = (
                    "AGUARDE OU PRESSIONE R"
                )

            cv2.putText(
                imagem,
                f"Resultado: {decisao}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                cores[decisao],
                2,
            )

            cv2.putText(
                imagem,
                status_armado,
                (20, 78),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (255, 255, 255),
                2,
            )

            cv2.putText(
                imagem,
                (
                    "ESPACO: enviar | "
                    "R: rearmar | "
                    "Q: sair"
                ),
                (
                    20,
                    imagem.shape[0] - 20,
                ),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )

            cv2.imshow(
                "Teste do ciclo EPI - MQTT",
                imagem,
            )

            # Publica automaticamente depois de
            # 15 quadros com a mesma decisão.
            if (
                armado
                and decisao in {
                    "LIBERADO",
                    "NEGADO",
                }
                and repeticoes
                >= QUADROS_ESTAVEIS
            ):
                publicado = publicar_decisao(
                    cliente,
                    conectado,
                    decisao,
                    deteccoes_atuais,
                )

                if publicado:
                    armado = False

            tecla = cv2.waitKey(1) & 0xFF

            # Q encerra.
            if tecla in {
                ord("q"),
                ord("Q"),
            }:
                break

            # R prepara um novo teste.
            if tecla in {
                ord("r"),
                ord("R"),
            }:
                armado = True
                repeticoes = 0

                print(
                    "Sistema rearmado."
                )

            # Espaço publica o resultado atual.
            if tecla == 32 and armado:
                publicado = publicar_decisao(
                    cliente,
                    conectado,
                    decisao,
                    deteccoes_atuais,
                )

                if publicado:
                    armado = False

    finally:
        camera.release()
        cv2.destroyAllWindows()

        cliente.loop_stop()
        cliente.disconnect()


# ============================================================
# INICIALIZAÇÃO
# ============================================================

if __name__ == "__main__":
    try:
        executar()

    except KeyboardInterrupt:
        print(
            "Teste encerrado pelo usuário."
        )

    except Exception as erro:
        print(
            f"ERRO: {erro}"
        )

        sys.exit(1)
