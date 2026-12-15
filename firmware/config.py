
"""
config.py

Configuracoes do firmware NetSonda.
Edite este arquivo para configurar a BitDogLab.
"""

# ==========================================
# WIFI
# ==========================================

WIFI_SSID = "NOME_DA_REDE"
WIFI_PASSWORD = "SENHA_DA_REDE"


# ==========================================
# IDENTIFICACAO DA PLACA
# ==========================================

DEVICE_ID = "BITDOG01"
TOKEN = "TOKEN_BITDOG01"


# ==========================================
# SERVIDOR TCP
# ==========================================

# ATENCAO:
# Coloque o IP do computador que executara
# o servidor NetSonda na rede do laboratorio.
#
# Nao use 127.0.0.1 nem 0.0.0.0.

SERVER_HOST = "192.168.1.100"
SERVER_PORT = 6666


# ==========================================
# INTERVALO E TEMPO LIMITE
# ==========================================

INTERVALO_TESTES = 30
TIMEOUT = 3


# ==========================================
# PINOS DA BITDOGLAB
# ==========================================

# Estes pinos sao configuraveis.
# Confirme o mapeamento da sua revisao da placa
# antes de conectar e testar os componentes.

MATRIX_PIN = 7

RGB_RED_PIN = 13
RGB_GREEN_PIN = 11
RGB_BLUE_PIN = 12

BUZZER_PIN = 21
BUTTON_A_PIN = 5

# Quantidade de LEDs da matriz 5x5.
MATRIX_LEDS = 25


# ==========================================
# ALVOS MONITORADOS
# ==========================================

# Use servicos do laboratorio ou servidores
# controlados pela equipe.

ALVOS = [

    {
        "nome": "servidor_tcp_1",
        "metodo": "tcp",
        "host": "192.168.1.100",
        "porta": 8080,
        "led": 0
    },

    {
        "nome": "servidor_tcp_2",
        "metodo": "tcp",
        "host": "192.168.1.100",
        "porta": 6666,
        "led": 1
    },

    {
        "nome": "dns_laboratorio",
        "metodo": "dns",
        "host": "servidor.lab",
        "porta": 80,
        "led": 2
    },

    {
        "nome": "pagina_http",
        "metodo": "http",
        "host": "192.168.1.100",
        "porta": 8080,
        "url": "http://192.168.1.100:8080/",
        "led": 3
    }

]
