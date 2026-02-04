import os
import zipfile
import pandas as pd
import glob
import shutil

# CONFIGURAÇÕES
INPUT_DIR = "data/raw"
EXTRACT_DIR = "data/raw/extracted"
OUTPUT_DIR = "data/processed"
FINAL_CSV = os.path.join(OUTPUT_DIR, "consolidado_despesas.csv")

def setup_dirs():
    if not os.path.exists(EXTRACT_DIR):
        os.makedirs(EXTRACT_DIR)
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def extrair_zips():
    """Extrai todos os zips de raw para extracted."""
    print("--- 1. EXTRAINDO ARQUIVOS ---")
    zips = glob.glob(os.path.join(INPUT_DIR, "*.zip"))
    
    for arquivo_zip in zips:
        try:
            print(f"Extraindo: {os.path.basename(arquivo_zip)}...")
            with zipfile.ZipFile(arquivo_zip, 'r') as zip_ref:
                zip_ref.extractall(EXTRACT_DIR)
        except Exception as e:
            print(f"Erro ao extrair {arquivo_zip}: {e}")

def limpar_valor_monetario(valor):
    """
    Transforma strings como '1.234,56' ou '-450,10' em float.
    Trata erros de conversão.
    """
    if pd.isna(valor): return 0.0
    if isinstance(valor, (int, float)): return float(valor)
    
    # Remove espaços
    valor = str(valor).strip()
    
    # Se o valor vier com padrão brasileiro (ponto separa milhar, virgula separa decimal)
    # Ex: 1.000,00 -> troca ponto por nada e virgula por ponto -> 1000.00
    if ',' in valor:
        valor = valor.replace('.', '').replace(',', '.')
    
    try:
        return float(valor)
    except:
        return 0.0

def processar_csvs():
    print("\n--- 2. PROCESSANDO E CONSOLIDANDO ---")
    
    # Mapeamento de colunas (ANS muda os nomes as vezes)
    # A esquerda o nome padrao que queremos, a direita as possiveis variacoes
    col_map = {
        'DATA': ['DATA', 'DT_REF', 'DT_REFERENCIA', 'TRIMESTRE'],
        'REG_ANS': ['REG_ANS', 'CD_OPERADORA', 'REGISTRO_ANS'],
        'CD_CONTA': ['CD_CONTA_CONTABIL', 'CD_CONTA'],
        'DESCRICAO': ['DESCRICAO', 'DS_CONTA'],
        'VALOR': ['VL_SALDO_FINAL', 'VL_SALDO', 'VALOR']
    }

    # Procura todos os CSVs extraídos (recursivamente)
    csv_files = glob.glob(os.path.join(EXTRACT_DIR, "**", "*.csv"), recursive=True)
    # Se não achar CSV, procura TXT (as vezes vem como txt)
    if not csv_files:
        csv_files = glob.glob(os.path.join(EXTRACT_DIR, "**", "*.txt"), recursive=True)

    dfs_consolidados = []

    for f in csv_files:
        # Filtro Inteligente: O teste pede "Demonstrações Contábeis" ou "Despesas".
        # Vamos ignorar arquivos que parecem ser apenas "Dicionários" ou "Anexos".
        if "dicionario" in f.lower() or "anexo" in f.lower():
            continue

        print(f"Lendo: {os.path.basename(f)}")
        
        try:
            # Tenta ler com encoding latin1 (comum no governo) e separador ponto-e-vírgula
            df = pd.read_csv(f, sep=';', encoding='latin1', dtype=str)
        except:
            try:
                # Tenta utf-8 e virgula
                df = pd.read_csv(f, sep=',', encoding='utf-8', dtype=str)
            except Exception as e:
                print(f" -> Erro ao ler arquivo {f}: {e}")
                continue

        # Normaliza nomes das colunas (tudo maiusculo)
        df.columns = [c.upper().strip() for c in df.columns]

        # Verifica se tem as colunas essenciais
        tem_conta = any(c in df.columns for c in col_map['CD_CONTA'])
        tem_valor = any(c in df.columns for c in col_map['VALOR'])
        
        if not (tem_conta and tem_valor):
            # print(" -> Arquivo ignorado (não parece contábil).")
            continue

        # Renomeia colunas para o nosso padrão
        for padrao, variacoes in col_map.items():
            for v in variacoes:
                if v in df.columns:
                    df.rename(columns={v: padrao}, inplace=True)
                    break
        
        # --- FILTRAGEM (CRUCIAL) ---
        # O teste pede "Despesas com Eventos/Sinistros".
        # Na contabilidade ANS, contas de Despesa começam com '4'.
        # Contas de Eventos/Sinistros geralmente são '41' (Eventos Conhecidos ou Avisados).
        # Vamos filtrar onde CD_CONTA começa com '4'.
        
        # Filtra apenas linhas de despesa
        df_despesas = df[df['CD_CONTA'].str.startswith('4', na=False)].copy()
        
        if df_despesas.empty:
            continue

        # Limpa e converte valores
        df_despesas['VALOR'] = df_despesas['VALOR'].apply(limpar_valor_monetario)
        
        # Precisamos extrair o ANO do nome do arquivo ou da coluna DATA se existir
        # Formato esperado no CSV DATA: 01/01/2023 ou 2023-01-01
        if 'DATA' in df_despesas.columns:
            # Pega os ultimos 4 digitos da primeira data valida
            exemplo_data = df_despesas['DATA'].iloc[0]
            ano = exemplo_data[-4:] if '/' in exemplo_data else exemplo_data[:4]
        else:
            ano = "DESCONHECIDO"

        df_despesas['ANO'] = ano
        
        # Seleciona apenas colunas finais
        cols_finais = ['REG_ANS', 'CD_CONTA', 'DESCRICAO', 'VALOR', 'ANO']
        # Adiciona colunas que faltam como vazias
        for c in cols_finais:
            if c not in df_despesas.columns:
                df_despesas[c] = ""
                
        dfs_consolidados.append(df_despesas[cols_finais])
        print(f" -> {len(df_despesas)} registros de despesas encontrados.")

    if not dfs_consolidados:
        print("Nenhum dado de despesa encontrado!")
        return

    # Concatena tudo
    print("\nConsolidando DataFrame final...")
    df_final = pd.concat(dfs_consolidados, ignore_index=True)
    
    # Tratamento final solicitado no teste 1.3
    # "CNPJs duplicados" -> Aqui usamos REG_ANS. Vamos agrupar?
    # O teste pede colunas: CNPJ, RazaoSocial, Trimestre, Ano, Valor Despesas
    
    # OBS: Os arquivos contábeis da ANS NÃO costumam ter CNPJ e Razão Social linha a linha,
    # apenas o REG_ANS (Registro da Operadora).
    # Precisaremos fazer o JOIN com o arquivo de cadastro (Teste 2.2) para pegar o CNPJ.
    # Por enquanto, vamos salvar com REG_ANS.
    
    df_final.to_csv(FINAL_CSV, index=False, sep=';', encoding='utf-8')
    print(f"Arquivo gerado com sucesso: {FINAL_CSV}")
    print(f"Total de linhas: {len(df_final)}")

if __name__ == "__main__":
    setup_dirs()
    extrair_zips()
    processar_csvs()