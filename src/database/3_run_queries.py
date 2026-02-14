import mysql.connector
import pandas as pd
import os

# CONFIGURAÇÕES
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'pecanha0xx0', 
    'database': 'intuitive_care_teste'
}

def rodar_queries():
    print("--- RELATÓRIOS DO BANCO DE DADOS ---")
    
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        
        # Query 1: Top 10 Operadoras
        print("\n>>> 1. TOP 10 OPERADORAS COM MAIORES DESPESAS (Último Ano)")
        sql1 = """
        SELECT o.reg_ans, LEFT(o.razao_social, 30) as razao_curta, 
               FORMAT(SUM(d.valor), 2, 'de_DE') as total_despesas
        FROM demonstracoes_contabeis d
        JOIN operadoras o ON d.reg_ans = o.reg_ans
        WHERE d.ano = (SELECT MAX(ano) FROM demonstracoes_contabeis)
        GROUP BY o.reg_ans, o.razao_social
        ORDER BY SUM(d.valor) DESC
        LIMIT 10;
        """
        
        df1 = pd.read_sql(sql1, conn)
        print(df1.to_string(index=False))

        # Query 2: Despesas por Ano
        print("\n>>> 2. EVOLUÇÃO DAS DESPESAS POR ANO")
        sql2 = """
        SELECT ano, FORMAT(SUM(valor), 2, 'de_DE') as total_anual
        FROM demonstracoes_contabeis
        GROUP BY ano
        ORDER BY ano DESC;
        """
        df2 = pd.read_sql(sql2, conn)
        print(df2.to_string(index=False))
        
        conn.close()
        
    except Exception as e:
        print(f"Erro ao rodar queries: {e}")

if __name__ == "__main__":
    rodar_queries()