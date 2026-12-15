
"""
operacoes_banco.py

Responsável por salvar as medições do NetSonda
e controlar a abertura e o encerramento de incidentes.
"""

import sqlite3
from pathlib import Path
from datetime import datetime


# Localização do banco, independentemente da pasta
# em que o programa for executado.
PASTA_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_BANCO = PASTA_PROJETO / "banco" / "netsonda.db"


def obter_instante():
    """Retorna a data e hora atual com fuso horário."""

    return datetime.now().astimezone().isoformat(timespec="seconds")


def salvar_medicao(mensagem):
    """Registra uma medição e atualiza os incidentes."""

    dispositivo = mensagem["device_id"]
    nome_alvo = mensagem["alvo"]
    metodo = mensagem["metodo"]
    status = mensagem["status"]
    latencia = mensagem.get("latencia_ms")

    # Validar os estados aceitos pelo sistema.
    if status not in ("ok", "falha"):
        raise ValueError("Status de medição inválido.")

    instante = obter_instante()

    with sqlite3.connect(CAMINHO_BANCO) as conexao:

        conexao.execute("PRAGMA foreign_keys = ON")

        cursor = conexao.cursor()

        # 1. Cadastrar a sonda, caso ainda não exista.
        cursor.execute("""
            INSERT OR IGNORE INTO sondas
                (device_id, nome, ultimo_contato)
            VALUES (?, ?, ?)
        """, (dispositivo, dispositivo, instante))

        # Atualizar o último contato da sonda.
        cursor.execute("""
            UPDATE sondas
            SET ultimo_contato = ?
            WHERE device_id = ?
        """, (instante, dispositivo))

        # Recuperar o ID da sonda.
        cursor.execute("""
            SELECT id FROM sondas
            WHERE device_id = ?
        """, (dispositivo,))

        sonda_id = cursor.fetchone()[0]

        # 2. Cadastrar o alvo, caso ainda não exista.
        # O host será refinado quando integrarmos o config.py.
        host = mensagem.get("host") or nome_alvo
        porta = mensagem.get("porta")
        url = mensagem.get("url")

        cursor.execute("""
            INSERT OR IGNORE INTO alvos
                (nome, metodo, host, porta, url)
            VALUES (?, ?, ?, ?, ?)
        """, (nome_alvo, metodo, host, porta, url))

        # Recuperar o ID do alvo.
        cursor.execute("""
            SELECT id FROM alvos
            WHERE nome = ?
        """, (nome_alvo,))

        alvo_id = cursor.fetchone()[0]

        # 3. Registrar a medição.
        cursor.execute("""
            INSERT INTO medicoes (
                sonda_id,
                alvo_id,
                instante,
                metodo,
                status,
                latencia_ms
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            sonda_id,
            alvo_id,
            instante,
            metodo,
            status,
            latencia
        ))

        # 4. Verificar se existe incidente aberto.
        cursor.execute("""
            SELECT id, inicio
            FROM incidentes
            WHERE sonda_id = ?
              AND alvo_id = ?
              AND fim IS NULL
            ORDER BY id DESC
            LIMIT 1
        """, (sonda_id, alvo_id))

        incidente = cursor.fetchone()

        if status == "falha":

            # Se não existe incidente, abrir um novo.
            if incidente is None:

                cursor.execute("""
                    INSERT INTO incidentes (
                        sonda_id,
                        alvo_id,
                        inicio
                    )
                    VALUES (?, ?, ?)
                """, (sonda_id, alvo_id, instante))

                print("INCIDENTE ABERTO:", nome_alvo)

        elif status == "ok":

            # Se existe incidente, registrar o retorno.
            if incidente is not None:

                incidente_id, inicio = incidente

                data_inicio = datetime.fromisoformat(inicio)
                data_fim = datetime.fromisoformat(instante)

                duracao = (
                    data_fim - data_inicio
                ).total_seconds()

                cursor.execute("""
                    UPDATE incidentes
                    SET fim = ?,
                        duracao_segundos = ?
                    WHERE id = ?
                """, (instante, duracao, incidente_id))

                print("INCIDENTE ENCERRADO:", nome_alvo)
                print(f"Duração: {duracao:.2f} segundos")

        # O bloco with confirma as alterações se tudo funcionar.
        # Se ocorrer uma exceção, a transação será revertida.

    print("Medição armazenada no SQLite:", dispositivo, nome_alvo)
