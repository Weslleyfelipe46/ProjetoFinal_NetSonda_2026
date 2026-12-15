
"""
verificar_banco.py

Mostra as tabelas existentes no banco NetSonda.
"""

import sqlite3

conexao = sqlite3.connect("banco/netsonda.db")

cursor = conexao.cursor()

cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""")

tabelas = cursor.fetchall()

print("Tabelas encontradas:")

for tabela in tabelas:
    print("-", tabela[0])

conexao.close()
