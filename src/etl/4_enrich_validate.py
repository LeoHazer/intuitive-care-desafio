import pandas as pd
import re
import os
import zipfile
import unicodedata

# CONFIGURAÇÕES
FILE_DESPESAS = "data/processed/consolidado_despesas.csv"
FILE_CADASTRO = "data/raw/Cadop_Ativas.csv"
OUTPUT_DIR = "data/processed"
FINAL_FILE = os.path.join(OUTPUT_DIR, "consolidado_final.csv")

def normalizar_texto(texto):
    """Remove acentos, espaços extras e coloca em maiúsculo."""
    if not isinstance(texto, str): return str(texto)
    nfkd = unicodedata.normalize('NFKD', texto)
    sem_acento = "".join([c for c in nfkd if not unicodedata.combining(c)])
    return sem_acento.upper().strip().replace(' ', '_').replace('.', '')

def limpar_cnpj_seguro(valor):
    """
    Função robusta para limpar CNPJ.
    Aceita floats, ints, strings e NaNs sem quebrar.
    """
    # 1. Se for vazio/nulo, retorna zerado
    if pd.isna(valor):
        return "00000000000000"
    
    # 2. Converte para string forçadamente
    texto = str(valor)
    
    # 3. Remove tudo que não é número
    apenas_numeros = re.sub(r'[^0-9]', '', texto)
    
    # 4. Se ficou vazio depois de limpar (ex: era "nan" ou "abc"), retorna zeros
    if not apenas_numeros:
        return "00000000000000"
        
    return apenas_numeros.zfill(14)

def validar_cnpj(cnpj):
    """Valida dígitos verificadores do CNPJ."""
    # O cnpj já chega limpo aqui pela função acima
    if len(cnpj) != 14: return False
    if cnpj == cnpj[0] * 14: return False # Ex: 00000000000000 é inválido
    
    try:
        tamanho = 12
        numeros = cnpj[:tamanho]
        digitos = cnpj[tamanho:]
        soma = 0
        pos = tamanho - 7
        for i in range(tamanho, 0, -1):
            soma += int(numeros[tamanho - i]) * pos
            pos -= 1
            if pos < 2: pos = 9
        resultado = soma % 11
        digito_1 = 0 if resultado < 2 else 11 - resultado

        if digito_1 != int(digitos[0]): return False

        tamanho = 13
        numeros = cnpj[:tamanho]
        soma = 0
        pos = tamanho - 7
        for i in range(tamanho, 0, -1):
            soma += int(numeros[tamanho - i]) * pos
            pos -= 1
            if pos < 2: pos = 9
        resultado = soma % 11
        digito_2 = 0 if resultado < 2 else 11 - resultado

        return digito_2 == int(digitos[1])
    except:
        return False

def carregar_cadastro_inteligente():
    print("   -> Lendo arquivo de cadastro...")
    try:
        # Tenta ler com quotechar para lidar com aspas duplas no CSV
        df = pd.read_csv(FILE_CADASTRO, sep=';', encoding='latin1', dtype=str, quotechar='"')
    except:
        try:
            df = pd.read_csv(FILE_CADASTRO, sep=';', encoding='utf-8', dtype=str, quotechar='"')
        except Exception as e:
            print(f"Erro crítico ao ler cadastro: {e}")
            return None

    # Normaliza cabeçalho
    mapa_colunas = {c: normalizar_texto(c) for c in df.columns}
    
    # Procura colunas chave
    col_reg = next((k for k, v in mapa_colunas.items() if 'REGISTRO' in v or 'REG_ANS' in v), None)
    col_cnpj = next((k for k, v in mapa_colunas.items() if 'CNPJ' in v), None)
    col_razao = next((k for k, v in mapa_colunas.items() if 'RAZAO' in v or 'NOME' in v), None)
    col_uf = next((k for k, v in mapa_colunas.items() if v == 'UF'), None)

    if not col_reg:
        print("ERRO: Coluna ID não encontrada.")
        return None

    print(f"      Mapeamento: ID='{col_reg}', CNPJ='{col_cnpj}', Razão='{col_razao}'")

    rename_map = {col_reg: 'REG_ANS', col_cnpj: 'NR_CNPJ', col_razao: 'RAZAO_SOCIAL', col_uf: 'UF'}
    rename_map = {k: v for k, v in rename_map.items() if k is not None}
    
    df.rename(columns=rename_map, inplace=True)
    return df[list(rename_map.values())]

def processar():
    print("--- 4. ENRIQUECIMENTO E VALIDAÇÃO (VERSÃO FINAL) ---")
    
    if not os.path.exists(FILE_DESPESAS):
        print(f"Erro: {FILE_DESPESAS} não existe.")
        return

    print("Carregando despesas...")
    df_despesas = pd.read_csv(FILE_DESPESAS, sep=';', encoding='utf-8', dtype={'REG_ANS': str})
    
    df_cadop = carregar_cadastro_inteligente()
    if df_cadop is None: return

    print("Realizando JOIN...")
    df_despesas['REG_ANS'] = df_despesas['REG_ANS'].astype(str)
    df_cadop['REG_ANS'] = df_cadop['REG_ANS'].astype(str)
    
    df_final = pd.merge(df_despesas, df_cadop, on='REG_ANS', how='left')

    print("Aplicando validações...")
    df_final['RAZAO_SOCIAL'] = df_final['RAZAO_SOCIAL'].fillna('RAZAO SOCIAL NAO ENCONTRADA')
    
    # --- CORREÇÃO DO ERRO ANTERIOR ---
    # Se não tiver coluna CNPJ (join falhou total), cria uma dummy
    if 'NR_CNPJ' not in df_final.columns:
        df_final['NR_CNPJ'] = "00000000000000"
    
    # Aplica a limpeza segura (que não quebra com float/nan)
    df_final['NR_CNPJ'] = df_final['NR_CNPJ'].apply(limpar_cnpj_seguro)
    
    # Valida
    df_final['CNPJ_VALIDO'] = df_final['NR_CNPJ'].apply(validar_cnpj)

    # Filtra valores positivos
    df_final['VALOR'] = pd.to_numeric(df_final['VALOR'], errors='coerce')
    original_len = len(df_final)
    df_final = df_final[df_final['VALOR'] > 0]
    print(f"Linhas removidas (Valor <= 0): {original_len - len(df_final)}")

    print("Salvando arquivos...")
    cols_export = ['NR_CNPJ', 'RAZAO_SOCIAL', 'REG_ANS', 'ANO', 'CD_CONTA', 'DESCRICAO', 'VALOR', 'UF', 'CNPJ_VALIDO']
    df_final = df_final[[c for c in cols_export if c in df_final.columns]]
    
    df_final.to_csv(FINAL_FILE, index=False, sep=';', encoding='utf-8')
    
    # Nome do ZIP com seu nome, conforme pedido no PDF
    zip_name = os.path.join(OUTPUT_DIR, "Teste_Fabio_Leite.zip")
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(FINAL_FILE, arcname="consolidado_despesas.csv")
    
    print(f"Sucesso! ZIP gerado em: {zip_name}")

if __name__ == "__main__":
    processar()