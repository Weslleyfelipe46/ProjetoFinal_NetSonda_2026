
"""
inicializar_banco.py

Cria o banco de dados SQLite do NetSonda
e suas quatro tabelas principais.
"""

import sqlite3


# Nome do arquivo do banco de dados.
CAMINHO_BANCO = "banco/netsonda.db".replace(" ", "")


def criar_banco():

    # Abre a conexão com o banco.
    conexao = sqlite3.connect(CAMINHO_BANCO)

    # Ativa a verificação das chaves estrangeiras.
    conexao.execute("PRAGMA foreign_keys = ON")

    cursor = conexao.cursor()

    # Tabela das placas BitDogLab.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sondas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL UNIQUE,
            nome TEXT,
            ultimo_contato TEXT
        )
    """)

    # Tabela dos serviços monitorados.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alvos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE,
            metodo TEXT NOT NULL,
            host TEXT NOT NULL,
            porta INTEGER,
            url TEXT,
            ativo INTEGER DEFAULT 1
        )
    """)

    # Tabela que armazena todas as medições.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sonda_id INTEGER NOT NULL,
            alvo_id INTEGER NOT NULL,
            instante TEXT NOT NULL,
            metodo TEXT NOT NULL,
            status TEXT NOT NULL,
            latencia_ms REAL,

            FOREIGN KEY (sonda_id)
                REFERENCES sondas(id),

            FOREIGN KEY (alvo_id)
                REFERENCES alvos(id)
        )
    """)

    # Tabela que registra as quedas dos serviços.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidentes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sonda_id INTEGER NOT NULL,
            alvo_id INTEGER NOT NULL,
            inicio TEXT NOT NULL,
            fim TEXT,
            duracao_segundos REAL,

            FOREIGN KEY (sonda_id)
                REFERENCES sondas(id),

            FOREIGN KEY (alvo_id)
                REFERENCES alvos(id)
        )
    """)

    # Índices para facilitar consultas futuras.
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_medicoes_alvo
        ON medicoes(alvo_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_incidentes_alvo
        ON incidentes(alvo_id)
    """)

    conexao.commit()

    conexao.close()

    print("Banco de dados criado com sucesso!")
    print("Tabelas: sondas, alvos, medicoes e incidentes.")


if __name__ == "__main__":
    criar_banco()
