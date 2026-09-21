import json
import os
import ssl
from pathlib import Path

import paho.mqtt.publish as publish
from dotenv import load_dotenv


PASTA_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(
    PASTA_PROJETO / ".env"
)


def obter_variavel_obrigatoria(nome):
    """Obtém e valida uma variável de ambiente."""

    valor = os.getenv(
        nome,
        "",
    ).strip()

    if not valor:
        raise RuntimeError(
            f"A variável {nome} não foi configurada."
        )

    return valor


def testar_publicacao_mqtt():
    """Publica um comando de teste no HiveMQ Cloud."""

    broker = obter_variavel_obrigatoria(
        "MQTT_BROKER"
    )

    usuario = obter_variavel_obrigatoria(
        "MQTT_USERNAME"
    )

    senha = obter_variavel_obrigatoria(
        "MQTT_PASSWORD"
    )

    topico = obter_variavel_obrigatoria(
        "MQTT_TOPIC_COMANDO"
    )

    porta = int(
        os.getenv(
            "MQTT_PORT",
            "8883",
        )
    )

    qos = int(
        os.getenv(
            "MQTT_QOS",
            "1",
        )
    )

    mensagem = {
        "resultado": "LIBERADO",
        "registro_id": 0,
        "origem": "TESTE_PYTHON",
    }

    payload = json.dumps(
        mensagem,
        ensure_ascii=False,
    )

    contexto_tls = ssl.create_default_context()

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
        tls=contexto_tls,
    )

    print("\nTESTE APROVADO")
    print("Conexão segura com o HiveMQ funcionando.")
    print(f"Tópico: {topico}")
    print(f"Mensagem publicada: {payload}")


if __name__ == "__main__":
    testar_publicacao_mqtt()