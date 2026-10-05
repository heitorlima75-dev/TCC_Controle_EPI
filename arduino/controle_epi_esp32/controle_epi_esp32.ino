#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <time.h>

#include "secrets.h"


// ============================================================
// CONFIGURAÇÕES DO HIVEMQ
// ============================================================

const char MQTT_BROKER[] =
    "c21822a64d3e4a8a9defc41d2a3fa167.s1.eu.hivemq.cloud";

const int MQTT_PORT = 8883;

const char MQTT_TOPIC_COMANDO[] =
    "tcc/controle_epi/acesso/comando";

const int MQTT_QOS = 1;


// ============================================================
// CONFIGURAÇÕES DOS LEDS
// ============================================================

const int PINO_LED_VERDE = 25;
const int PINO_LED_VERMELHO = 26;

const unsigned long TEMPO_SINALIZACAO = 3000;

bool sinalizacaoAtiva = false;
unsigned long inicioSinalizacao = 0;


// ============================================================
// CERTIFICADO RAIZ DO LET'S ENCRYPT
// ISRG ROOT X1
// ============================================================

static const char CERTIFICADO_RAIZ[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAw
TzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2Vh
cmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4
WhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJu
ZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBY
MTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygc
h77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+
0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6U
A5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sW
T8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyH
B5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UC
B5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUv
KBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWn
OlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTn
jh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbw
qHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CI
rU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNV
HRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkq
hkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZL
ubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ
3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KK
NFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5
ORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7Ur
TkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdC
jNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVc
oyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq
4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPA
mRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57d
emyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc=
-----END CERTIFICATE-----
)EOF";


// ============================================================
// CLIENTES DE REDE
// ============================================================

WiFiClientSecure clienteSeguro;
PubSubClient clienteMqtt(clienteSeguro);

unsigned long ultimaTentativaMqtt = 0;

const unsigned long INTERVALO_RECONEXAO_MQTT = 5000;


// ============================================================
// CONTROLE DOS LEDS
// ============================================================

void desligarLeds() {
    digitalWrite(
        PINO_LED_VERDE,
        LOW
    );

    digitalWrite(
        PINO_LED_VERMELHO,
        LOW
    );
}


void sinalizarLiberado() {
    digitalWrite(
        PINO_LED_VERMELHO,
        LOW
    );

    digitalWrite(
        PINO_LED_VERDE,
        HIGH
    );

    inicioSinalizacao = millis();
    sinalizacaoAtiva = true;

    Serial.println(
        "Resultado identificado: LIBERADO"
    );

    Serial.println(
        "LED verde acionado por 3 segundos."
    );
}


void sinalizarNegado() {
    digitalWrite(
        PINO_LED_VERDE,
        LOW
    );

    digitalWrite(
        PINO_LED_VERMELHO,
        HIGH
    );

    inicioSinalizacao = millis();
    sinalizacaoAtiva = true;

    Serial.println(
        "Resultado identificado: NEGADO"
    );

    Serial.println(
        "LED vermelho acionado por 3 segundos."
    );
}


void atualizarSinalizacao() {
    if (!sinalizacaoAtiva) {
        return;
    }

    unsigned long momentoAtual = millis();

    if (
        momentoAtual - inicioSinalizacao
        >= TEMPO_SINALIZACAO
    ) {
        desligarLeds();

        sinalizacaoAtiva = false;

        Serial.println(
            "Sinalização finalizada."
        );
    }
}


// ============================================================
// CONEXÃO WI-FI
// ============================================================

void conectarWifi() {
    Serial.println();

    Serial.print(
        "Conectando ao Wi-Fi: "
    );

    Serial.println(WIFI_SSID);

    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.persistent(false);

    WiFi.begin(
        WIFI_SSID,
        WIFI_PASSWORD
    );

    int tentativas = 0;

    while (
        WiFi.status() != WL_CONNECTED
        && tentativas < 60
    ) {
        delay(500);
        Serial.print(".");
        tentativas++;
    }

    Serial.println();

    if (WiFi.status() != WL_CONNECTED) {
        Serial.println(
            "Não foi possível conectar ao Wi-Fi."
        );

        Serial.println(
            "O ESP32 será reiniciado."
        );

        delay(3000);
        ESP.restart();
    }

    Serial.println(
        "Wi-Fi conectado com sucesso."
    );

    Serial.print("Endereço IP: ");
    Serial.println(WiFi.localIP());
}


// ============================================================
// SINCRONIZAÇÃO DO RELÓGIO
// Necessária para validar o certificado TLS
// ============================================================

void sincronizarRelogio() {
    Serial.println(
        "Sincronizando horário pela internet..."
    );

    configTime(
        0,
        0,
        "pool.ntp.org",
        "time.nist.gov"
    );

    time_t horarioAtual = time(nullptr);

    int tentativas = 0;

    while (
        horarioAtual < 1700000000
        && tentativas < 60
    ) {
        delay(500);
        Serial.print(".");

        horarioAtual = time(nullptr);
        tentativas++;
    }

    Serial.println();

    if (horarioAtual < 1700000000) {
        Serial.println(
            "Não foi possível sincronizar o horário."
        );

        Serial.println(
            "O ESP32 será reiniciado."
        );

        delay(3000);
        ESP.restart();
    }

    Serial.println(
        "Horário sincronizado com sucesso."
    );
}


// ============================================================
// INTERPRETAÇÃO DA MENSAGEM MQTT
// ============================================================

String normalizarMensagem(
    String mensagem
) {
    mensagem.replace(" ", "");
    mensagem.replace("\n", "");
    mensagem.replace("\r", "");
    mensagem.replace("\t", "");

    return mensagem;
}


bool mensagemPossuiResultado(
    const String& mensagem,
    const char* resultado
) {
    String trechoEsperado =
        "\"resultado\":\"";

    trechoEsperado += resultado;
    trechoEsperado += "\"";

    return (
        mensagem.indexOf(trechoEsperado) >= 0
    );
}


// ============================================================
// RECEBIMENTO DAS MENSAGENS MQTT
// ============================================================

void receberMensagem(
    char* topico,
    byte* conteudo,
    unsigned int tamanho
) {
    String mensagem;

    mensagem.reserve(tamanho);

    for (
        unsigned int indice = 0;
        indice < tamanho;
        indice++
    ) {
        mensagem += static_cast<char>(
            conteudo[indice]
        );
    }

    Serial.println();

    Serial.println(
        "================================"
    );

    Serial.println(
        "Mensagem MQTT recebida"
    );

    Serial.print("Tópico: ");
    Serial.println(topico);

    Serial.print("Conteúdo: ");
    Serial.println(mensagem);

    String mensagemNormalizada =
        normalizarMensagem(mensagem);

    if (
        mensagemPossuiResultado(
            mensagemNormalizada,
            "LIBERADO"
        )
    ) {
        sinalizarLiberado();
    }
    else if (
        mensagemPossuiResultado(
            mensagemNormalizada,
            "NEGADO"
        )
    ) {
        sinalizarNegado();
    }
    else {
        Serial.println(
            "Resultado MQTT não reconhecido."
        );

        Serial.println(
            "Nenhum LED foi acionado."
        );
    }

    Serial.println(
        "================================"
    );
}


// ============================================================
// IDENTIFICAÇÃO DO ESP32
// ============================================================

String criarIdentificadorMqtt() {
    uint64_t identificadorChip =
        ESP.getEfuseMac();

    String identificador =
        "controle-epi-esp32-";

    identificador += String(
        static_cast<uint32_t>(
            identificadorChip
        ),
        HEX
    );

    return identificador;
}


// ============================================================
// CONEXÃO MQTT
// ============================================================

bool conectarMqtt() {
    if (WiFi.status() != WL_CONNECTED) {
        return false;
    }

    Serial.println();

    Serial.println(
        "Conectando ao HiveMQ..."
    );

    String identificador =
        criarIdentificadorMqtt();

    Serial.print("Cliente MQTT: ");
    Serial.println(identificador);

    bool conectado = clienteMqtt.connect(
        identificador.c_str(),
        MQTT_USERNAME,
        MQTT_PASSWORD
    );

    if (!conectado) {
        Serial.print(
            "Falha na conexão MQTT. Código: "
        );

        Serial.println(
            clienteMqtt.state()
        );

        return false;
    }

    Serial.println(
        "Conectado ao HiveMQ com sucesso."
    );

    bool inscrito = clienteMqtt.subscribe(
        MQTT_TOPIC_COMANDO,
        MQTT_QOS
    );

    if (!inscrito) {
        Serial.println(
            "Não foi possível assinar o tópico."
        );

        clienteMqtt.disconnect();

        return false;
    }

    Serial.print(
        "Inscrito no tópico: "
    );

    Serial.println(
        MQTT_TOPIC_COMANDO
    );

    Serial.println(
        "Aguardando mensagens..."
    );

    return true;
}


// ============================================================
// CONFIGURAÇÃO INICIAL
// ============================================================

void setup() {
    Serial.begin(115200);

    delay(1000);

    pinMode(
        PINO_LED_VERDE,
        OUTPUT
    );

    pinMode(
        PINO_LED_VERMELHO,
        OUTPUT
    );

    desligarLeds();

    Serial.println();

    Serial.println(
        "================================"
    );

    Serial.println(
        "CONTROLE DE EPI - ESP32"
    );

    Serial.println(
        "================================"
    );

    conectarWifi();
    sincronizarRelogio();

    clienteSeguro.setCACert(
        CERTIFICADO_RAIZ
    );

    clienteMqtt.setServer(
        MQTT_BROKER,
        MQTT_PORT
    );

    clienteMqtt.setCallback(
        receberMensagem
    );

    clienteMqtt.setKeepAlive(60);
    clienteMqtt.setBufferSize(512);

    conectarMqtt();
}


// ============================================================
// EXECUÇÃO CONTÍNUA
// ============================================================

void loop() {
    if (WiFi.status() != WL_CONNECTED) {
        conectarWifi();
        sincronizarRelogio();
    }

    if (!clienteMqtt.connected()) {
        unsigned long momentoAtual =
            millis();

        if (
            momentoAtual
            - ultimaTentativaMqtt
            >= INTERVALO_RECONEXAO_MQTT
        ) {
            ultimaTentativaMqtt =
                momentoAtual;

            conectarMqtt();
        }
    }

    clienteMqtt.loop();

    atualizarSinalizacao();

    delay(10);
}