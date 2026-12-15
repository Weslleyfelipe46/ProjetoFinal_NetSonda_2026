
"""
consultar_dados.py

Consulta os registros armazenados no banco NetSonda.
"""

import sqlite3
from pathlib import Path


# Caminho do banco de dados.
PASTA_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_BANCO = PASTA_PROJETO / "banco" / "netsonda.db"


def consultar_tabela(conexao, tabela):
    """Consulta e exibe todos os registros de uma tabela."""

    print(f"\n{'=' * 50}")
    print(f"TABELA: {tabela.upper()}")
    print("=" * 50)

    cursor = conexao.execute(f"SELECT * FROM {tabela}")

    registros = cursor.fetchall()

    if not registros:
        print("Nenhum registro encontrado.")
        return

    # Exibe os nomes das colunas.
    colunas = [coluna[0] for coluna in cursor.description]
    print("Colunas:", colunas)

    # Exibe os registros.
    for registro in registros:
        print(registro)


def main():
    """Abre o banco e consulta as quatro tabelas."""

    try:
        with sqlite3.connect(CAMINHO_BANCO) as conexao:

            tabelas = [
                "sondas",
                "alvos",
                "medicoes",
                "incidentes"
            ]

            for tabela in tabelas:
                consultar_tabela(conexao, tabela)

    except sqlite3.Error as erro:
        print(f"Erro ao consultar o banco: {erro}")


if __name__ == "__main__":
    main()
