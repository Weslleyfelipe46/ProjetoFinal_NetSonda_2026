
"""
servidor_tcp.py

Servidor TCP do projeto NetSonda.
Recebe mensagens JSON de várias sondas simultaneamente
e salva as medições e os incidentes no SQLite.
"""

import socket
import threading
import json
import sqlite3

from banco.operacoes_banco import salvar_medicao


# Configurações do servidor
HOST = "0.0.0.0"
PORTA = 6666

# Tokens autorizados para cada dispositivo.
# Estes são tokens de teste. Depois serão protegidos
# em um arquivo de configuração fora do repositório.
TOKENS = {
    "BITDOG01": "TOKEN_BITDOG01",
    "BITDOG02": "TOKEN_BITDOG02"
}


def enviar_json(conexao, mensagem):
    """Envia uma mensagem JSON terminada em quebra de linha."""

    texto = json.dumps(
        mensagem,
        ensure_ascii=False
    ) + "\n"

    conexao.sendall(texto.encode("utf-8"))


def atender_cliente(conexao, endereco):
    """Atende uma conexão individual."""

    print(f"\nConexão recebida de {endereco}")

    dispositivo = None

    try:
        # Cria um arquivo associado ao socket.
        arquivo = conexao.makefile("r", encoding="utf-8")

        with arquivo:

            # A primeira mensagem deve identificar a placa.
            linha = arquivo.readline()

            if not linha:
                return

            identificacao = json.loads(linha)

            if identificacao.get("tipo") != "identificacao":
                enviar_json(conexao, {
                    "tipo": "erro",
                    "mensagem": "Identificacao obrigatoria"
                })
                return

            dispositivo = identificacao.get("device_id")
            token = identificacao.get("token")

            # Verifica se o dispositivo e o token são válidos.
            if TOKENS.get(dispositivo) != token:
                enviar_json(conexao, {
                    "tipo": "erro",
                    "mensagem": "Dispositivo nao autorizado"
                })

                print("Dispositivo nao autorizado.")
                return

            print(f"Dispositivo autorizado: {dispositivo}")

            enviar_json(conexao, {
                "tipo": "identificacao",
                "status": "ok"
            })

            # Recebe as medições enquanto a conexão estiver ativa.
            for linha in arquivo:

                if not linha.strip():
                    continue

                mensagem = json.loads(linha)

                if mensagem.get("tipo") != "medicao":
                    print("Mensagem desconhecida.")
                    continue

                # A placa não pode enviar medições em nome
                # de outro dispositivo.
                if mensagem.get("device_id") != dispositivo:
                    print("Identificacao divergente.")
                    break

                print("\nNova medição recebida:")
                print(json.dumps(
                    mensagem,
                    indent=4,
                    ensure_ascii=False
                ))

                # Salva a medição no SQLite e verifica incidentes.
                salvar_medicao(mensagem)

                print("Medição processada e salva no banco.")

    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Mensagem recebida em formato invalido.")

    except (sqlite3.Error, ValueError, KeyError) as erro:
        print(f"Erro ao processar medição: {erro}")

    except OSError as erro:
        print(f"Erro de comunicacao: {erro}")

    finally:
        conexao.close()
        print(f"Conexao encerrada: {endereco}")


def iniciar_servidor():
    """Cria o servidor e aceita várias conexões."""

    servidor = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    servidor.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    servidor.bind((HOST, PORTA))
    servidor.listen()

    print("=" * 45)
    print("        SERVIDOR NETSONDA")
    print("=" * 45)
    print(f"Escutando na porta {PORTA}...")
    print("Aguardando dispositivos...\n")

    try:

        while True:

            conexao, endereco = servidor.accept()

            # Cada cliente será atendido por uma thread.
            thread = threading.Thread(
                target=atender_cliente,
                args=(conexao, endereco)
            )

            thread.start()

    except KeyboardInterrupt:
        print("\nServidor encerrado.")

    finally:
        servidor.close()


if __name__ == "__main__":
    iniciar_servidor()
