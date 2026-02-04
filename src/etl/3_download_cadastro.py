import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import urllib3

urllib3.disable_warnings()

URL_CADASTRO = "https://dadosabertos.ans.gov.br/FTP/PDA/operadoras_de_plano_de_saude_ativas/"
OUTPUT_DIR = "data/raw"

def baixar_cadastro():
    print("--- 3. BAIXANDO CADASTRO DE OPERADORAS ---")
    
    try:
        response = requests.get(URL_CADASTRO, verify=False)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Procura o arquivo .csv (geralmente Relatorio_Cadop_... .csv)
        # As vezes vem zipado, as vezes csv direto. Vamos procurar CSV ou ZIP.
        target_link = None
        for link in soup.find_all('a'):
            href = link.get('href')
            if href and (href.lower().endswith('.csv') or href.lower().endswith('.zip')):
                target_link = href
                break
        
        if not target_link:
            print("Erro: Nenhum arquivo de cadastro encontrado.")
            return

        url_final = urljoin(URL_CADASTRO, target_link)
        nome_arquivo = "Cadop_Ativas.csv" # Vamos renomear para facilitar
        
        # Se for ZIP, baixamos como zip e extraimos depois. Mas geralmente é CSV.
        if target_link.endswith('.zip'):
             nome_arquivo = "Cadop_Ativas.zip"

        caminho = os.path.join(OUTPUT_DIR, nome_arquivo)
        
        print(f"Baixando de: {url_final}")
        with requests.get(url_final, stream=True, verify=False) as r:
            with open(caminho, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        
        print(f"Sucesso: {caminho}")

    except Exception as e:
        print(f"Erro no download do cadastro: {e}")

if __name__ == "__main__":
    baixar_cadastro()