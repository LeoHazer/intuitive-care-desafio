import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import urllib3
import re

# Desabilita avisos de SSL (necessário para o site da ANS)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# CONFIGURAÇÕES
BASE_URL = "https://dadosabertos.ans.gov.br/FTP/PDA/demonstracoes_contabeis/"
OUTPUT_DIR = "data/raw"

def setup_download_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Diretório criado: {OUTPUT_DIR}")

def get_soup(url):
    try:
        response = requests.get(url, verify=False, timeout=30)
        response.raise_for_status()
        return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Erro ao acessar {url}: {e}")
        return None

def baixar_arquivo(url, nome_salvo):
    caminho_final = os.path.join(OUTPUT_DIR, nome_salvo)
    
    if os.path.exists(caminho_final):
        print(f"   [SKIP] Arquivo já existe: {nome_salvo}")
        return

    print(f"   [DOWNLOADING] {nome_salvo}...")
    try:
        # TRADE-OFF: stream=True
        # Baixamos em chunks para não sobrecarregar a memória RAM,
        # caso o arquivo seja muito grande.
        with requests.get(url, stream=True, verify=False) as r:
            r.raise_for_status()
            with open(caminho_final, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        print(f"   [OK] Sucesso.")
    except Exception as e:
        print(f"   [ERRO] Falha: {e}")
        # Remove arquivo incompleto se der erro
        if os.path.exists(caminho_final): os.remove(caminho_final)

def main():
    setup_download_dir()
    print(f"--- INICIANDO DOWNLOADER (ESTRUTURA PLANA) ---")
    
    # 1. Pega lista de ANOS
    soup_raiz = get_soup(BASE_URL)
    anos_encontrados = []
    
    if soup_raiz:
        for link in soup_raiz.find_all('a'):
            href = link.get('href')
            # Limpa a string para pegar apenas números (ex: "2023/")
            texto_limpo = href.strip('/')
            if texto_limpo.isdigit() and len(texto_limpo) == 4:
                anos_encontrados.append(texto_limpo)
    
    # Ordena decrescente: 2025, 2024, 2023...
    anos_encontrados.sort(reverse=True)
    print(f"Anos encontrados: {anos_encontrados}")

    candidatos = [] # Lista de todos os zips encontrados nos anos recentes

    # 2. Varre os anos para achar os arquivos ZIP
    # Olhamos os 3 últimos anos para garantir
    for ano in anos_encontrados[:3]:
        url_ano = urljoin(BASE_URL, f"{ano}/")
        print(f"\nVerificando arquivos em: {ano}...")
        
        soup_ano = get_soup(url_ano)
        if not soup_ano: continue

        for link in soup_ano.find_all('a'):
            href = link.get('href')
            if not href or not href.lower().endswith('.zip'):
                continue
            
            # Esperamos nomes como "1T2023.zip" ou "4T2022.zip"
            # Vamos usar Regex para extrair Trimestre e Ano do nome do arquivo
            # Padrão: (Digito) seguido de "T" seguido de (Digitos)
            match = re.search(r'(\d)T(\d{4})', href, re.IGNORECASE)
            
            if match:
                trimestre = int(match.group(1)) # Ex: 1
                ano_arquivo = int(match.group(2)) # Ex: 2023
                
                # Criamos um ID numérico para ordenar facilmente.
                # Ex: 2023 e Trimestre 4 vira 20234
                sort_id = (ano_arquivo * 10) + trimestre
                
                candidatos.append({
                    "id": sort_id,
                    "ano": ano_arquivo,
                    "trim": trimestre,
                    "url": urljoin(url_ano, href),
                    "nome_original": href
                })
                print(f" -> Encontrado: {href}")

    # 3. Seleciona os TOP 3 (maiores IDs = datas mais recentes)
    candidatos.sort(key=lambda x: x['id'], reverse=True)
    top_3 = candidatos[:3]

    if not top_3:
        print("\n[ERRO CRÍTICO] Nenhum arquivo no padrão 'NTAAAA.zip' encontrado.")
        return

    print(f"\n--- BAIXANDO OS 3 ÚLTIMOS ---")
    for item in top_3:
        # Padroniza o nome para facilitar o processamento depois
        # Ex: 2023_4T_dados.zip
        nome_final = f"{item['ano']}_{item['trim']}T_dados.zip"
        baixar_arquivo(item['url'], nome_final)

if __name__ == "__main__":
    main()