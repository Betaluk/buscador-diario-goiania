import streamlit as st
import requests
from bs4 import BeautifulSoup
import pypdf
import io
from urllib.parse import urljoin
import urllib3

# Desativa avisos de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- FUNÇÕES DE BUSCA ---
def buscar_nome_no_pdf(url_pdf, nome_pesquisa):
    try:
        resposta = requests.get(url_pdf, timeout=30, verify=False)
        resposta.raise_for_status()
        
        arquivo_pdf = io.BytesIO(resposta.content)
        leitor_pdf = pypdf.PdfReader(arquivo_pdf)
        
        paginas_encontradas = []
        for num_pagina, pagina in enumerate(leitor_pdf.pages, start=1):
            texto = pagina.extract_text()
            if texto and nome_pesquisa.lower() in texto.lower():
                paginas_encontradas.append(num_pagina)
                
        return paginas_encontradas
    except Exception as e:
        return []

# --- INTERFACE WEB ---
st.set_page_config(page_title="Buscador do Diário Oficial", page_icon="🔎")

st.title("🔎 Buscador - Diário Oficial de Goiânia")
st.write("Pesquise nomes diretamente nos PDFs publicados pela Prefeitura.")

# Formulário para o usuário preencher
with st.form("form_busca"):
    nome_input = st.text_input("Nome a ser pesquisado:", "Alessandra da Silva Barbosa")
    ano_input = st.selectbox("Ano de publicação:", ["2026", "2025", "2024"])
    limite_arquivos = st.slider("Quantos diários recentes deseja ler?", 1, 30, 5)
    
    botao_buscar = st.form_submit_button("Iniciar Busca 🚀")

if botao_buscar:
    if not nome_input:
        st.warning("Por favor, digite um nome para pesquisar.")
    else:
        url_lista = f"https://www.goiania.go.gov.br/shtml//portal/casacivil/lista_diarios.asp?ano={ano_input}"
        url_base = "https://www.goiania.go.gov.br"
        
        with st.status(f"Acessando portal do ano {ano_input}...", expanded=True) as status:
            try:
                resposta = requests.get(url_lista, timeout=15, verify=False)
                resposta.raise_for_status()
                
                soup = BeautifulSoup(resposta.text, 'html.parser')
                links = soup.find_all('a', href=True)
                
                links_pdf = {urljoin(url_base, link['href']) for link in links if '.pdf' in link['href'].lower()}
                links_ordenados = sorted(list(links_pdf), reverse=True)[:limite_arquivos]
                
                if not links_ordenados:
                    status.update(label="Nenhum PDF encontrado.", state="error")
                else:
                    st.write(f"Encontrados {len(links_pdf)} diários. Analisando os {limite_arquivos} mais recentes...")
                    
                    encontrou_algum = False
                    
                    # Barra de progresso visual
                    barra_progresso = st.progress(0)
                    
                    for indice, link_pdf in enumerate(links_ordenados):
                        st.write(f"Lendo: {link_pdf.split('/')[-1]}...")
                        paginas = buscar_nome_no_pdf(link_pdf, nome_input)
                        
                        if paginas:
                            encontrou_algum = True
                            st.success(f"**Nome Encontrado!**")
                            st.markdown(f"**📄 Arquivo:** [{link_pdf}]({link_pdf})")
                            st.markdown(f"**🔖 Páginas:** {', '.join(map(str, paginas))}")
                            st.markdown("---")
                            
                        # Atualiza a barra de progresso
                        barra_progresso.progress((indice + 1) / len(links_ordenados))
                    
                    if encontrou_algum:
                        status.update(label="Busca concluída com sucesso!", state="complete")
                    else:
                        status.update(label=f"'{nome_input}' não encontrado nos últimos {limite_arquivos} diários.", state="complete")
                        
            except Exception as e:
                status.update(label=f"Erro ao acessar o site: {e}", state="error")