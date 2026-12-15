
"""
main.py

Firmware principal do projeto NetSonda.

Executado na BitDogLab com MicroPython.
"""

import network
import socket
import json
import time
import machine
import neopixel

import config


# ==========================================
# INICIALIZACAO DOS COMPONENTES
# ==========================================

# Matriz de LEDs 5x5.
matriz = neopixel.NeoPixel(
    machine.Pin(config.MATRIX_PIN),
    config.MATRIX_LEDS
)

# LED RGB.
led_vermelho = machine.Pin(
    config.RGB_RED_PIN,
    machine.Pin.OUT
)

led_verde = machine.Pin(
    config.RGB_GREEN_PIN,
    machine.Pin.OUT
)

led_azul = machine.Pin(
    config.RGB_BLUE_PIN,
    machine.Pin.OUT
)

# Buzzer.
buzzer = machine.PWM(
    machine.Pin(config.BUZZER_PIN)
)

buzzer.freq(1000)
buzzer.duty_u16(0)

# Botao A.
botao_a = machine.Pin(
    config.BUTTON_A_PIN,
    machine.Pin.IN,
    machine.Pin.PULL_UP
)


# ==========================================
# VARIAVEIS GLOBAIS
# ==========================================

wifi = network.WLAN(network.STA_IF)

conexao_servidor = None

# Guarda o ultimo estado de cada alvo.
estados_anteriores = {}

# Controla o alarme.
alarme_ativo = False


# ==========================================
# INDICADORES VISUAIS
# ==========================================

def atualizar_led_rgb(estado):
    """Atualiza o LED RGB conforme o estado geral."""

    if estado == "ok":
        led_vermelho.value(0)
        led_verde.value(1)
        led_azul.value(0)

    elif estado == "falha":
        led_vermelho.value(1)
        led_verde.value(0)
        led_azul.value(0)

    else:
        led_vermelho.value(0)
        led_verde.value(0)
        led_azul.value(0)


def atualizar_matriz(alvo, estado):
    """Atualiza o LED associado a um alvo."""

    indice = alvo["led"]

    if estado == "ok":
        matriz[indice] = (0, 30, 0)

    else:
        matriz[indice] = (30, 0, 0)

    matriz.write()


# ==========================================
# BUZZER E BOTAO
# ==========================================

def ativar_alarme():
    """Ativa o buzzer."""

    global alarme_ativo

    alarme_ativo = True

    buzzer.freq(1000)
    buzzer.duty_u16(20000)


def silenciar_alarme():
    """Desliga o buzzer."""

    global alarme_ativo

    alarme_ativo = False

    buzzer.duty_u16(0)


def verificar_botao():
    """Verifica se o botao A foi pressionado."""

    if botao_a.value() == 0:

        if alarme_ativo:
            silenciar_alarme()
            print("Alarme silenciado pelo botao A.")

        # Pequeno intervalo para evitar leituras repetidas.
        time.sleep_ms(300)


# ==========================================
# CONEXAO WIFI
# ==========================================

def conectar_wifi():
    """Conecta a BitDogLab a rede Wi-Fi."""

    print("Conectando ao Wi-Fi...")

    wifi.active(True)

    if not wifi.isconnected():

        wifi.connect(
            config.WIFI_SSID,
            config.WIFI_PASSWORD
        )

        inicio = time.ticks_ms()

        while not wifi.isconnected():

            verificar_botao()

            if time.ticks_diff(
                time.ticks_ms(),
                inicio
            ) > 15000:

                raise OSError("Tempo limite do Wi-Fi.")

            time.sleep_ms(200)

    print("Wi-Fi conectado!")
    print("Endereco IP:", wifi.ifconfig()[0])


# ==========================================
# LEITURA DE UMA LINHA TCP
# ==========================================

def receber_linha(conexao):
    """Recebe dados ate encontrar uma quebra de linha."""

    dados = b""

    while b"\n" not in dados:

        parte = conexao.recv(1)

        if not parte:
            raise OSError("Conexao encerrada pelo servidor.")

        dados += parte

    return dados.split(b"\n", 1)[0].decode("utf-8")


# ==========================================
# CONEXAO COM O SERVIDOR NETSONDA
# ==========================================

def conectar_servidor():
    """Abre conexao TCP e autentica a placa."""

    global conexao_servidor

    if conexao_servidor is not None:
        return True

    try:

        print("Conectando ao servidor NetSonda...")

        novo_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        novo_socket.settimeout(config.TIMEOUT)

        novo_socket.connect((
            config.SERVER_HOST,
            config.SERVER_PORT
        ))

        identificacao = {
            "tipo": "identificacao",
            "device_id": config.DEVICE_ID,
            "token": config.TOKEN
        }

        texto = json.dumps(identificacao) + "\n"

        novo_socket.sendall(
            texto.encode("utf-8")
        )

        resposta = json.loads(
            receber_linha(novo_socket)
        )

        if resposta.get("status") != "ok":

            novo_socket.close()

            raise OSError("Placa nao autorizada.")

        conexao_servidor = novo_socket

        print("Placa autenticada no servidor!")

        return True

    except Exception as erro:

        print("Erro de conexao TCP:", erro)

        conexao_servidor = None

        return False


def fechar_conexao():
    """Fecha a conexao atual com o servidor."""

    global conexao_servidor

    if conexao_servidor is not None:

        try:
            conexao_servidor.close()

        except OSError:
            pass

        conexao_servidor = None


# ==========================================
# TESTE TCP
# ==========================================

def testar_tcp(alvo):
    """Verifica se uma porta TCP aceita conexao."""

    inicio = time.ticks_ms()

    conexao = None

    try:

        endereco = socket.getaddrinfo(
            alvo["host"],
            alvo["porta"]
        )[0][-1]

        conexao = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        conexao.settimeout(config.TIMEOUT)
        conexao.connect(endereco)

        latencia = time.ticks_diff(
            time.ticks_ms(),
            inicio
        )

        return "ok", latencia

    except OSError:

        return "falha", None

    finally:

        if conexao is not None:
            conexao.close()


# ==========================================
# TESTE DNS
# ==========================================

def testar_dns(alvo):
    """Verifica se o nome do host pode ser resolvido."""

    inicio = time.ticks_ms()

    try:

        socket.getaddrinfo(
            alvo["host"],
            alvo.get("porta", 80)
        )

        latencia = time.ticks_diff(
            time.ticks_ms(),
            inicio
        )

        return "ok", latencia

    except OSError:

        return "falha", None


# ==========================================
# TESTE HTTP
# ==========================================

def testar_http(alvo):
    """Faz uma requisicao HTTP e verifica o codigo de resposta."""

    conexao = None

    try:

        url = alvo["url"]

        if not url.startswith("http://"):
            return "falha", None

        endereco_url = url[7:]

        partes = endereco_url.split("/", 1)

        host_porta = partes[0]

        caminho = "/"

        if len(partes) > 1:
            caminho = "/" + partes[1]

        if ":" in host_porta:

            host, porta_texto = host_porta.rsplit(":", 1)
            porta = int(porta_texto)

        else:

            host = host_porta
            porta = 80

        inicio = time.ticks_ms()

        endereco = socket.getaddrinfo(
            host,
            porta
        )[0][-1]

        conexao = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        conexao.settimeout(config.TIMEOUT)
        conexao.connect(endereco)

        requisicao = (
            "GET " + caminho + " HTTP/1.0\r\n"
            "Host: " + host + "\r\n"
            "Connection: close\r\n\r\n"
        )

        conexao.sendall(
            requisicao.encode("utf-8")
        )

        resposta = conexao.recv(256).decode("utf-8")

        linha_status = resposta.split("\r\n", 1)[0]
        partes_status = linha_status.split()

        if len(partes_status) < 2:
            return "falha", None

        codigo = int(partes_status[1])

        latencia = time.ticks_diff(
            time.ticks_ms(),
            inicio
        )

        if 200 <= codigo < 400:
            return "ok", latencia

        return "falha", latencia

    except (OSError, ValueError):

        return "falha", None

    finally:

        if conexao is not None:
            conexao.close()


# ==========================================
# EXECUCAO DOS TESTES
# ==========================================

def executar_teste(alvo):
    """Escolhe o teste conforme o metodo configurado."""

    metodo = alvo["metodo"]

    if metodo == "tcp":
        return testar_tcp(alvo)

    elif metodo == "dns":
        return testar_dns(alvo)

    elif metodo == "http":
        return testar_http(alvo)

    return "falha", None


# ==========================================
# ENVIO DA MEDICAO AO SERVIDOR
# ==========================================

def enviar_medicao(alvo, estado, latencia):
    """Envia o resultado ao servidor TCP."""

    global conexao_servidor

    mensagem = {
        "tipo": "medicao",
        "device_id": config.DEVICE_ID,
        "sonda": config.DEVICE_ID.lower(),
        "alvo": alvo["nome"],
        "metodo": alvo["metodo"],
        "status": estado,
        "latencia_ms": latencia,
        "host": alvo.get("host"),
        "porta": alvo.get("porta"),
        "url": alvo.get("url")
    }

    texto = json.dumps(mensagem) + "\n"

    # Tenta enviar; se a conexao cair,
    # reconecta e tenta novamente.
    for tentativa in range(2):

        if conexao_servidor is None:
            conectar_servidor()

        if conexao_servidor is None:
            return False

        try:

            conexao_servidor.sendall(
                texto.encode("utf-8")
            )

            print("Medicao enviada:", alvo["nome"])

            return True

        except OSError as erro:

            print("Falha no envio:", erro)

            fechar_conexao()

    return False


# ==========================================
# CONTROLE DOS ESTADOS E INCIDENTES
# ==========================================

def processar_resultado(alvo, estado, latencia):
    """Atualiza indicadores e detecta transicao para falha."""

    nome = alvo["nome"]

    estado_anterior = estados_anteriores.get(nome)

    # Alarme somente quando ocorre transicao OK -> falha.
    if estado_anterior == "ok" and estado == "falha":

        ativar_alarme()

        print("ALERTA: alvo ficou indisponivel:", nome)

    estados_anteriores[nome] = estado

    atualizar_matriz(alvo, estado)

    print(
        nome,
        "| Estado:",
        estado,
        "| Latencia:",
        latencia
    )

    enviar_medicao(
        alvo,
        estado,
        latencia
    )


# ==========================================
# ESTADO GERAL
# ==========================================

def atualizar_estado_geral():
    """Define o estado geral da sonda."""

    if not estados_anteriores:
        atualizar_led_rgb("indefinido")
        return

    if "falha" in estados_anteriores.values():
        atualizar_led_rgb("falha")

    else:
        atualizar_led_rgb("ok")


# ==========================================
# ESPERA ENTRE OS CICLOS
# ==========================================

def aguardar_proximo_ciclo():
    """Aguarda o intervalo configurado, verificando o botao."""

    inicio = time.ticks_ms()

    while time.ticks_diff(
        time.ticks_ms(),
        inicio
    ) < config.INTERVALO_TESTES * 1000:

        verificar_botao()

        if not wifi.isconnected():
            print("Wi-Fi desconectado.")
            fechar_conexao()
            conectar_wifi()

        time.sleep_ms(100)


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    """Executa o monitoramento continuamente."""

    print("\n================================")
    print("       NETSONDA BITDOGLAB")
    print("================================")

    conectar_wifi()

    conectar_servidor()

    while True:

        print("\nIniciando ciclo de monitoramento...")

        for alvo in config.ALVOS:

            verificar_botao()

            estado, latencia = executar_teste(alvo)

            processar_resultado(
                alvo,
                estado,
                latencia
            )

        atualizar_estado_geral()

        print("Ciclo finalizado.")

        aguardar_proximo_ciclo()


# ==========================================
# INICIO
# ==========================================

try:

    main()

except KeyboardInterrupt:

    print("Monitoramento interrompido.")

finally:

    fechar_conexao()

    buzzer.duty_u16(0)

    matriz.fill((0, 0, 0))
    matriz.write()

    atualizar_led_rgb("indefinido")
