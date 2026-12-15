
"""
cliente_teste.py

Simula uma BitDogLab enviando medições
para o servidor NetSonda.
"""

import socket
import json
import threading
import time


HOST = "127.0.0.1"
PORTA = 6666


def enviar_mensagem(conexao, mensagem):
    """Envia uma mensagem JSON em uma linha."""

    texto = json.dumps(mensagem) + "\n"

    conexao.sendall(texto.encode("utf-8"))


def simular_placa(device_id, token, alvo):

    try:

        # Abre conexão TCP com o servidor.
        with socket.create_connection(
            (HOST, PORTA),
            timeout=5
        ) as conexao:

            arquivo = conexao.makefile(
                "r",
                encoding="utf-8"
            )

            # Primeira mensagem: identificação.
            enviar_mensagem(conexao, {
                "tipo": "identificacao",
                "device_id": device_id,
                "token": token
            })

            resposta = json.loads(arquivo.readline())

            print(device_id, ":", resposta)

            if resposta.get("status") != "ok":
                return

            # Envia três medições de exemplo.
            

            for numero in range(3):
                
                # Primeira medição simula uma falha.
                # Segunda e terceira simulam o funcionamento normal.
                status = "falha" if numero == 0 else "ok"

                medicao = {
                    "tipo": "medicao",
                    "device_id": device_id,
                    "sonda": device_id.lower(),
                    "alvo": alvo,
                    "metodo": "tcp",
                    "status": status,
                    "latencia_ms": 10.5 + numero
                }

                enviar_mensagem(conexao, medicao)

                print(
                    device_id,
                    "- Medição:",
                    numero + 1,
                    "- Status:",
                    status
                )

                time.sleep(2)

    except OSError as erro:
        print(f"Erro em {device_id}: {erro}")


if __name__ == "__main__":

    # Simula duas placas simultaneamente.
    placa1 = threading.Thread(
        target=simular_placa,
        args=(
            "BITDOG01",
            "TOKEN_BITDOG01",
            "web"
        )
    )

    placa2 = threading.Thread(
        target=simular_placa,
        args=(
            "BITDOG02",
            "TOKEN_BITDOG02",
            "dns"
        )
    )

    placa1.start()
    placa2.start()

    placa1.join()
    placa2.join()

    print("\nTeste finalizado.")
