#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ESP32Servo.h>
#include <time.h>

#include "secrets.h"


// ============================================================
// HIVEMQ
// ============================================================

const char MQTT_BROKER[] =
    "c21822a64d3e4a8a9defc41d2a3fa167.s1.eu.hivemq.cloud";

const int MQTT_PORT = 8883;

const char MQTT_TOPIC_COMANDO[] =
    "tcc/controle_epi/acesso/comando";

const int MQTT_QOS = 1;


// ============================================================
// PINOS DEFINITIVOS
// ============================================================

const int PINO_LED_VERDE = 25;
const int PINO_SERVO = 26;
const int PINO_LED_VERMELHO = 27;


// ============================================================
// CONFIGURAÇÕES DO SERVO
// ============================================================

// Faixa comprovadamente funcional no MG945.
// O braço deve ser encaixado horizontalmente com o servo em 10 graus.
// Ao receber LIBERADO, ele se desloca 80 graus até a posição levantada.
const int ANGULO_FECHADO = 90;
const int ANGULO_ABERTO = 10;

const unsigned long TEMPO_ABERTO = 5000;
const unsigned long TEMPO_NEGADO = 3000;


// ============================================================
// CERTIFICADO ISRG ROOT X1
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
// OBJETOS
// ============================================================

WiFiClientSecure clienteSeguro;
PubSubClient clienteMqtt(clienteSeguro);
Servo servoAcesso;


// ============================================================
// ESTADOS
// ============================================================

enum EstadoAcesso {
    FECHADO,
    LIBERADO,
    NEGADO
};

EstadoAcesso estadoAtual = FECHADO;

unsigned long inicioEstado = 0;
unsigned long ultimaTentativaMqtt = 0;

const unsigned long INTERVALO_RECONEXAO = 5000;


// ============================================================
// CONTROLE DOS LEDS E SERVO
// ============================================================

void desligarLeds() {
    digitalWrite(PINO_LED_VERDE, LOW);
    digitalWrite(PINO_LED_VERMELHO, LOW);
}


void fecharServo() {
    servoAcesso.write(ANGULO_FECHADO);
}


void estadoSeguro() {
    fecharServo();
    desligarLeds();

    estadoAtual = FECHADO;
    inicioEstado = 0;

    Serial.println(
        "Estado seguro: servo fechado."
    );
}


void liberarAcesso() {
    digitalWrite(PINO_LED_VERMELHO, LOW);
    digitalWrite(PINO_LED_VERDE, HIGH);

    servoAcesso.write(ANGULO_ABERTO);

    estadoAtual = LIBERADO;
    inicioEstado = millis();

    Serial.println();
    Serial.println("ACESSO LIBERADO");
    Serial.println("LED verde ligado.");
    Serial.println("Servo aberto.");
}


void negarAcesso() {
    fecharServo();

    digitalWrite(PINO_LED_VERDE, LOW);
    digitalWrite(PINO_LED_VERMELHO, HIGH);

    estadoAtual = NEGADO;
    inicioEstado = millis();

    Serial.println();
    Serial.println("ACESSO NEGADO");
    Serial.println("LED vermelho ligado.");
    Serial.println("Servo mantido fechado.");
}


void atualizarSaidas() {
    unsigned long tempoDecorrido =
        millis() - inicioEstado;

    if (
        estadoAtual == LIBERADO &&
        tempoDecorrido >= TEMPO_ABERTO
    ) {
        Serial.println(
            "Tempo de liberação finalizado."
        );

        estadoSeguro();
    }

    else if (
        estadoAtual == NEGADO &&
        tempoDecorrido >= TEMPO_NEGADO
    ) {
        Serial.println(
            "Sinalização de acesso negado finalizada."
        );

        estadoSeguro();
    }
}


// ============================================================
// WI-FI
// ============================================================

void conectarWifi() {
    Serial.println();
    Serial.print("Conectando ao Wi-Fi: ");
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
        WiFi.status() != WL_CONNECTED &&
        tentativas < 60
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

        estadoSeguro();

        delay(3000);
        ESP.restart();
    }

    Serial.println(
        "Wi-Fi conectado com sucesso."
    );

    Serial.print("IP: ");
    Serial.println(WiFi.localIP());
}


// ============================================================
// RELÓGIO PARA TLS
// ============================================================

void sincronizarRelogio() {
    Serial.println(
        "Sincronizando horário..."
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
        horarioAtual < 1700000000 &&
        tentativas < 60
    ) {
        delay(500);
        Serial.print(".");

        horarioAtual = time(nullptr);
        tentativas++;
    }

    Serial.println();

    if (horarioAtual < 1700000000) {
        Serial.println(
            "Falha ao sincronizar horário."
        );

        estadoSeguro();

        delay(3000);
        ESP.restart();
    }

    Serial.println(
        "Horário sincronizado."
    );
}


// ============================================================
// PROCESSAMENTO DOS COMANDOS
// ============================================================

String normalizarMensagem(
    String mensagem
) {
    mensagem.replace(" ", "");
    mensagem.replace("\n", "");
    mensagem.replace("\r", "");
    mensagem.replace("\t", "");

    mensagem.toUpperCase();

    return mensagem;
}


bool possuiResultado(
    const String& mensagem,
    const char* resultado
) {
    String esperado =
        "\"RESULTADO\":\"";

    esperado += resultado;
    esperado += "\"";

    return mensagem.indexOf(esperado) >= 0;
}


void processarComando(
    String mensagem
) {
    String mensagemNormalizada =
        normalizarMensagem(mensagem);

    bool comandoLiberado =
        mensagemNormalizada == "LIBERADO" ||
        mensagemNormalizada == "LIBERAR" ||
        possuiResultado(
            mensagemNormalizada,
            "LIBERADO"
        );

    bool comandoNegado =
        mensagemNormalizada == "NEGADO" ||
        mensagemNormalizada == "NEGAR" ||
        possuiResultado(
            mensagemNormalizada,
            "NEGADO"
        );

    if (comandoLiberado) {
        liberarAcesso();
    }

    else if (comandoNegado) {
        negarAcesso();
    }

    else {
        Serial.print(
            "Comando não reconhecido: "
        );

        Serial.println(mensagem);

        estadoSeguro();
    }
}


// ============================================================
// CALLBACK MQTT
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

    processarComando(mensagem);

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
            "Falha MQTT. Código: "
        );

        Serial.println(
            clienteMqtt.state()
        );

        return false;
    }

    Serial.println(
        "Conectado ao HiveMQ."
    );

    bool inscrito = clienteMqtt.subscribe(
        MQTT_TOPIC_COMANDO,
        MQTT_QOS
    );

    if (!inscrito) {
        Serial.println(
            "Falha ao assinar o tópico."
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

    return true;
}


// ============================================================
// SETUP
// ============================================================

void setup() {
    Serial.begin(115200);
    delay(1000);

    pinMode(PINO_LED_VERDE, OUTPUT);
    pinMode(PINO_LED_VERMELHO, OUTPUT);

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

    servoAcesso.setPeriodHertz(50);

    servoAcesso.attach(
        PINO_SERVO,
        500,
        2400
    );

    // Aguarda o sinal PWM estabilizar antes de comandar a posição inicial.
    delay(500);

    estadoSeguro();

    // Dá tempo para o servo chegar à posição fechada antes de iniciar a rede.
    delay(1000);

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

    Serial.println();
    Serial.println(
        "Sistema iniciado."
    );

    Serial.println(
        "Digite LIBERADO ou NEGADO no Monitor Serial para testar."
    );
}


// ============================================================
// LOOP
// ============================================================

void loop() {
    if (WiFi.status() != WL_CONNECTED) {
        estadoSeguro();

        conectarWifi();
        sincronizarRelogio();
    }

    if (!clienteMqtt.connected()) {
        if (estadoAtual == LIBERADO) {
            negarAcesso();
        }

        unsigned long momentoAtual =
            millis();

        if (
            momentoAtual -
            ultimaTentativaMqtt >=
            INTERVALO_RECONEXAO
        ) {
            ultimaTentativaMqtt =
                momentoAtual;

            conectarMqtt();
        }
    }

    if (clienteMqtt.connected()) {
        clienteMqtt.loop();
    }

    // Permite testar pelo Monitor Serial.
    if (Serial.available()) {
        String comando =
            Serial.readStringUntil('\n');

        processarComando(comando);
    }

    atualizarSaidas();

    delay(10);
}
