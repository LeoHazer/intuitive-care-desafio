import requests
from bs4 import BeautifulSoup
import urllib3

urllib3.disable_warnings()

# Vamos direto na fonte: Pasta de 2023
URL_ALVO = "https://dadosabertos.ans.gov.br/FTP/PDA/demonstracoes_contabeis/2023/"

print(f"--- ESPIANDO A PASTA 2023 ---")
try:
    response = requests.get(URL_ALVO, verify=False, timeout=20)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    links = soup.find_all('a')
    
    print(f"Conteúdo encontrado em {URL_ALVO}:")
    for link in links:
        href = link.get('href')
        texto = link.text.strip()
        # Ignora links de ordenação (?C=...)
        if href and '?' not in href and href != '/FTP/PDA/':
            print(f"   [ITEM] Texto: '{texto}'  |  Href: '{href}'")

except Exception as e:
    print(f"Erro: {e}")