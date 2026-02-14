import pandas as pd
import mysql.connector
from mysql.connector import Error
import os

# --- CONFIGURAÇÕES DO BANCO ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'pecanha0xx0',  
    'database': 'intuitive_care_teste'
}

# --- RESOLUÇÃO DE CAMINHOS (FIX PARA WINDOWS) ---
# Pega o diretório onde este script está (src/database)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Sobe dois níveis para chegar na raiz do projeto
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
# Monta o caminho para o CSV e SQL
FILE_CSV = os.path.join(PROJECT_ROOT, "data", "processed", "consolidado_final.csv")
SCHEMA_FILE = os.path.join(BASE_DIR, "1_create_schema.sql")

def executar_sql_script(cursor, script_file):
    print(f"Lendo script SQL: {script_file}")
    try:
        with open(script_file, 'r', encoding='utf-8-sig') as f:
            content = f.read()
        
        commands = content.split(';')
        for cmd in commands:
            cmd = cmd.strip()
            if cmd:
                try:
                    cursor.execute(cmd)
                except Error as e:
                    # Ignora erros de "já existe"
                    if "Duplicate" not in str(e) and "exists" not in str(e):
                        print(f"   Aviso SQL: {e}")
    except Exception as e:
        print(f"Erro ao ler SQL: {e}")

def carregar_dados():
    print("--- INICIANDO CARGA NO BANCO DE DADOS (V3) ---")
    print(f"Diretório Base: {PROJECT_ROOT}")
    print(f"Procurando CSV em: {FILE_CSV}")

    # 1. Verifica se o arquivo existe ANTES de tentar conectar
    if not os.path.exists(FILE_CSV):
        print("\n[ERRO FATAL] O arquivo CSV não foi encontrado!")
        print("Verifique se a pasta 'data/processed' contém o arquivo 'consolidado_final.csv'.")
        print("DICA: Se tiver apenas o .zip, extraia o csv dele.")
        return

    # 2. Conexão Inicial (Criação do Banco)
    try:
        conn_init = mysql.connector.connect(host=DB_CONFIG['host'], user=DB_CONFIG['user'], password=DB_CONFIG['password'])
        cursor_init = conn_init.cursor()
        executar_sql_script(cursor_init, SCHEMA_FILE)
        cursor_init.close()
        conn_init.close()
    except Error as e:
        print(f"Erro de conexão inicial: {e}")
        return

    # 3. Conexão com o Banco Selecionado
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        conn.autocommit = False 
    except Error as e:
        print(f"Erro ao conectar no banco: {e}")
        return

    # 4. Leitura e Transformação do CSV
    print("Lendo CSV...")
    try:
        df = pd.read_csv(FILE_CSV, sep=';', encoding='utf-8', dtype=str)
    except Exception as e:
        print(f"Erro ao abrir o CSV: {e}")
        return
    
    # Tratamento de valores
    df['VALOR'] = df['VALOR'].apply(lambda x: float(str(x).replace(',', '.')) if pd.notnull(x) else 0.0)
    
    # 5. Carga Operadoras
    print("Inserindo Operadoras...")
    df_ops = df[['REG_ANS', 'NR_CNPJ', 'RAZAO_SOCIAL', 'UF']].drop_duplicates(subset=['REG_ANS'])
    df_ops['UF'] = df_ops['UF'].fillna('ND') # Garante que não quebre se UF for nula
    
    query_ops = """
    INSERT INTO operadoras (reg_ans, cnpj, razao_social, uf)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE razao_social=VALUES(razao_social), uf=VALUES(uf)
    """
    dados_ops = [tuple(x) for x in df_ops.values]
    cursor.executemany(query_ops, dados_ops)
    conn.commit()

    # 6. Carga Despesas
    print("Inserindo Despesas...")
    cursor.execute("TRUNCATE TABLE demonstracoes_contabeis") # Limpa para não duplicar
    
    df_desp = df[['REG_ANS', 'ANO', 'CD_CONTA', 'DESCRICAO', 'VALOR']].copy()
    df_desp['TRIMESTRE'] = '4T' # Valor padrão
    
    query_desp = """
    INSERT INTO demonstracoes_contabeis (reg_ans, ano, cd_conta, descricao, valor, trimestre)
    VALUES (%s, %s, %s, %s, %s, %s)
    """
    
    # Executa em lotes
    dados_desp = [tuple(x) for x in df_desp.values]
    batch_size = 5000
    total = len(dados_desp)
    
    for i in range(0, total, batch_size):
        batch = dados_desp[i:i + batch_size]
        cursor.executemany(query_desp, batch)
        print(f"   Progresso: {min(i+batch_size, total)} / {total}")
        
    conn.commit()
    print("\n--- SUCESSO TOTAL! BANCO CARREGADO ---")
    cursor.close()
    conn.close()

if __name__ == "__main__":
    carregar_dados()