#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WhatsApp Business API Webhook - Drogaria Cloe
Sistema de automação com regras de horário de atendimento
"""

from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import requests
import logging
from datetime import datetime
import pytz
import os
import json
import hashlib
import unicodedata
import uuid

from importar_asasys import import_asasys_file

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ==================== CONFIGURAÇÕES ====================
# IMPORTANTE: Preencha estas variáveis com seus dados
VERIFY_TOKEN = "_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ"
WHATSAPP_TOKEN = "EAAQ41xdHHfkBRVUga4AIlgnZBkLEIUn6Nq9TkInKwAVvGSMUsrPzvDa6KvZA2Ga5afUs4DH8kTYQe5QMhWZC9UDHjSwRijaGwoqJ7xWXTKPTtRIpcZCqo0jkSpgTAPQ1I5fUH1OfGtgsovUKLa1DLCSi1GD4FEq7ZCymHZBZBBZBAL0BxSnFZAPj7HGGvZAFMzXMgTZARZAlcbbYnEsGLLl2psnZCHbrZBRE15BZC9gnFrJR7IJEfRfwVU1oi3vZAxDduDP2mYQyXYZCBJJgPIEnQOSmw4kW3aZAUz2hFUc0MC"  # Token que você copiou da Meta
PHONE_NUMBER_ID = "1117476428115889"  # ID do número que apareceu na tela

# Fuso horário
TIMEZONE = pytz.timezone('America/Sao_Paulo')

# ==================== DASHBOARD SYNC ====================
DASHBOARD_URL = os.environ.get('DASHBOARD_URL', 'https://dashboard-drogaria-c-t57yjb.abacusai.app')
SYNC_TOKEN = os.environ.get('SYNC_TOKEN', 'drogaria-cloe-sync-2024')

def sincronizar_dashboard(tipo, dados):
    """Envia dados para o dashboard Next.js"""
    try:
        url = f"{DASHBOARD_URL}/api/webhook-sync"
        headers = {
            "Authorization": f"Bearer {SYNC_TOKEN}",
            "Content-Type": "application/json"
        }
        payload = {"type": tipo, "data": dados}
        resp = requests.post(url, json=payload, headers=headers, timeout=5)
        if resp.status_code == 200:
            logger.info(f"✅ Dashboard sincronizado: {tipo}")
        else:
            logger.warning(f"⚠️ Dashboard sync falhou: {resp.status_code} - {resp.text}")
    except Exception as e:
        logger.warning(f"⚠️ Erro ao sincronizar dashboard: {e}")

# Arquivo para registrar solicitações de atendimento humano
SOLICITACOES_FILE = '/tmp/solicitacoes_atendimento.json'

# Arquivo para registrar pedidos deixados fora do horário
PEDIDOS_FORA_HORARIO_FILE = '/tmp/pedidos_fora_horario.json'

# Catálogo de produtos
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOGO_FILE = os.path.join(BASE_DIR, 'catalogo_produtos.json')
CONFIG_ASASYS_FILE = os.path.join(BASE_DIR, 'config_asasys.json')
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads_asasys')
ULTIMO_UPLOAD_ASASYS_FILE = os.path.join(BASE_DIR, 'ultimo_upload_asasys.json')
RELATORIO_IMPORTACAO_FILE = os.path.join(BASE_DIR, 'relatorio_importacao_asasys.json')

# Promoções e encartes
PROMOCOES_FILE = os.path.join(BASE_DIR, 'promocoes.json')
PROMOCOES_UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads', 'promocoes')
PROMOCOES_CATEGORIAS = {'encarte_semanal', 'promocao', 'produto_destaque', 'novidade'}
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_IMAGE_UPLOAD_BYTES = 5 * 1024 * 1024

app.config['MAX_CONTENT_LENGTH'] = MAX_IMAGE_UPLOAD_BYTES

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROMOCOES_UPLOAD_DIR, exist_ok=True)

CATALOGO_ESTADO_CACHE = {
    'mtime': None,
    'hash': None,
    'atualizado_em': None
}


# ==================== REGRAS DE HORÁRIO ====================
def esta_em_horario_atendimento():
    """
    Verifica se está dentro do horário de atendimento.

    Regras:
    - Segunda a sexta: 08:00 às 20:00
    - Sábado: 09:00 às 20:00
    - Domingo e feriados: 09:00 às 14:00
    """
    now = datetime.now(TIMEZONE)
    hora_atual = now.hour
    minuto_atual = now.minute
    dia_semana = now.weekday()  # 0=Segunda, 6=Domingo

    # Converter para minutos desde meia-noite
    minutos_atual = hora_atual * 60 + minuto_atual

    # Segunda a Sexta (0-4)
    if dia_semana <= 4:
        inicio = 8 * 60  # 08:00
        fim = 20 * 60    # 20:00
        return inicio <= minutos_atual < fim

    # Sábado (5)
    elif dia_semana == 5:
        inicio = 9 * 60  # 09:00
        fim = 20 * 60    # 20:00
        return inicio <= minutos_atual < fim

    # Domingo (6)
    else:
        inicio = 9 * 60  # 09:00
        fim = 14 * 60    # 14:00
        return inicio <= minutos_atual < fim


def formatar_hora_atual(now):
    """Formata hora para o padrão conversacional (ex: 23h, 22h30)."""
    if now.minute == 0:
        return f"{now.hour}h"
    return f"{now.hour}h{now.minute:02d}"


def obter_frase_tempo_retorno(now):
    """Retorna frase dinâmica para quando o pedido será tratado."""
    dia_semana = now.weekday()  # 0=Segunda, 6=Domingo
    minutos_atual = now.hour * 60 + now.minute

    # Domingo após 14h
    if dia_semana == 6 and minutos_atual >= 14 * 60:
        return "na segunda-feira"

    # Madrugada (00:00 até 07:59)
    if 0 <= now.hour < 8:
        return "assim que abrirmos"

    # Noite (20:00 em diante)
    if now.hour >= 20:
        return "pra amanhã"

    # Fora do horário por padrão
    return "assim que abrirmos"


def obter_mensagem_fora_horario(nome_cliente=None, referencia=None):
    """Retorna a mensagem acolhedora para fora do horário com dados dinâmicos."""
    now = referencia or datetime.now(TIMEZONE)
    hora_atual = formatar_hora_atual(now)
    frase_retorno = obter_frase_tempo_retorno(now)

    saudacao = f"Olá, {nome_cliente}! 👋" if nome_cliente else "Olá! 👋"

    return (
        f"{saudacao}\n\n"
        "Sou seu atendente virtual da Drogaria Cloé! 💊\n\n"
        "Nosso horário de atendimento é:\n"
        "- *Seg a sex:* 8h às 20h\n"
        "- *Sáb:* 9h às 20h\n"
        "- *Dom e feriados:* 9h às 14h\n\n"
        f"Como já são {hora_atual}, nosso atendimento presencial já encerrou. "
        "Mas deixe sua mensagem com o que precisa que assim que disponíveis, iremos lhe atender! 🥰\n\n"
        f"Precisa de alguma coisa? Posso anotar seu pedido {frase_retorno}! 😊"
    )


# ==================== ATENDIMENTO HUMANO ====================
def detectar_solicitacao_humano(mensagem):
    """Detecta quando o cliente solicita atendimento humano."""
    if not mensagem:
        return False

    mensagem_normalizada = " ".join(mensagem.lower().strip().split())

    if mensagem_normalizada in {'3', '3️⃣'}:
        return True

    palavras_chave = [
        'atendente',
        'humano',
        'pessoa',
        'falar com alguém',
        'falar com alguem',
        'operador',
        'farmacêutico',
        'farmaceutico',
        'atendimento',
        'preciso de ajuda',
        'urgente',
        'emergência',
        'emergencia'
    ]

    return any(palavra in mensagem_normalizada for palavra in palavras_chave)


def salvar_solicitacao_atendimento(numero, mensagem, status='pendente'):
    """Salva solicitação de atendimento humano em arquivo JSON."""
    registro = {
        'numero': numero,
        'mensagem': mensagem,
        'data_hora': datetime.now(TIMEZONE).isoformat(),
        'status': status
    }

    solicitacoes = []
    if os.path.exists(SOLICITACOES_FILE):
        try:
            with open(SOLICITACOES_FILE, 'r', encoding='utf-8') as arquivo:
                dados = json.load(arquivo)
                if isinstance(dados, list):
                    solicitacoes = dados
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"⚠️ Falha ao carregar arquivo de solicitações, recriando arquivo: {str(e)}")

    solicitacoes.append(registro)

    with open(SOLICITACOES_FILE, 'w', encoding='utf-8') as arquivo:
        json.dump(solicitacoes, arquivo, ensure_ascii=False, indent=2)

    return registro


def carregar_pedidos_fora_horario():
    """Carrega pedidos deixados fora do horário de atendimento."""
    if not os.path.exists(PEDIDOS_FORA_HORARIO_FILE):
        return []

    try:
        with open(PEDIDOS_FORA_HORARIO_FILE, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)
            return dados if isinstance(dados, list) else []
    except (json.JSONDecodeError, OSError) as e:
        logger.warning(f"⚠️ Falha ao carregar pedidos fora do horário: {str(e)}")
        return []


def salvar_pedidos_fora_horario(pedidos):
    """Persiste pedidos deixados fora do horário de atendimento."""
    with open(PEDIDOS_FORA_HORARIO_FILE, 'w', encoding='utf-8') as arquivo:
        json.dump(pedidos, arquivo, ensure_ascii=False, indent=2)


def registrar_evento_fora_horario(numero, tipo, mensagem=None, nome_cliente=None, status=None):
    """Registra eventos de conversa fora do horário (aviso e pedidos)."""
    pedidos = carregar_pedidos_fora_horario()
    pedidos.append({
        'numero': numero,
        'nome_cliente': nome_cliente,
        'tipo': tipo,
        'mensagem': mensagem,
        'data_hora': datetime.now(TIMEZONE).isoformat(),
        'status': status or tipo
    })
    salvar_pedidos_fora_horario(pedidos)


def cliente_ja_recebeu_aviso_fora_horario(numero):
    """Verifica se o último evento do cliente fora do horário foi o aviso inicial."""
    pedidos = carregar_pedidos_fora_horario()

    for item in reversed(pedidos):
        if item.get('numero') == numero:
            return item.get('tipo') == 'aviso_fora_horario'

    return False


def registrar_pedido_fora_horario(numero, mensagem, nome_cliente=None):
    """Registra pedido/mensagem do cliente para retorno futuro."""
    registrar_evento_fora_horario(
        numero=numero,
        tipo='pedido_fora_horario',
        mensagem=mensagem,
        nome_cliente=nome_cliente,
        status='pendente_fora_horario'
    )


def notificar_atendente(numero, mensagem, registro):
    """Loga notificação para atendente (preparado para integração futura)."""
    logger.info(
        "🔔 Notificação de atendente | número=%s | data_hora=%s | status=%s | mensagem=%s",
        numero,
        registro['data_hora'],
        registro['status'],
        mensagem
    )


def processar_solicitacao_atendimento_humano(numero_cliente, mensagem):
    """Processa solicitação de atendimento humano (apenas dentro do horário)."""
    registro = salvar_solicitacao_atendimento(
        numero=numero_cliente,
        mensagem=mensagem,
        status='pendente_dentro_horario'
    )

    notificar_atendente(numero_cliente, mensagem, registro)

    logger.info(
        "🙋 Solicitação de atendimento humano registrada | número=%s | em_horario=True",
        numero_cliente
    )

    return (
        "Perfeito! Já encaminhei você para um atendente humano 😊 "
        "Um farmacêutico vai te chamar em instantes."
    )


# ==================== CATÁLOGO DE PRODUTOS ====================
def normalizar_texto(texto):
    """Normaliza texto para facilitar comparações."""
    if not texto:
        return ''

    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(char for char in texto if not unicodedata.combining(char))
    return ' '.join(texto.lower().strip().split())


def carregar_catalogo():
    """Lê o catálogo de produtos do arquivo JSON."""
    catalogo_padrao = {'categorias': [], 'produtos': [], 'moeda': 'BRL'}

    if not os.path.exists(CATALOGO_FILE):
        logger.warning(f"⚠️ Catálogo não encontrado em {CATALOGO_FILE}")
        return catalogo_padrao

    try:
        with open(CATALOGO_FILE, 'r', encoding='utf-8') as arquivo:
            catalogo = json.load(arquivo)

        if not isinstance(catalogo.get('categorias'), list):
            catalogo['categorias'] = []
        if not isinstance(catalogo.get('produtos'), list):
            catalogo['produtos'] = []

        return catalogo
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"❌ Erro ao carregar catálogo: {str(e)}")
        return catalogo_padrao


def gerar_hash_arquivo(path_arquivo):
    """Gera hash SHA256 de um arquivo para detectar mudanças reais de conteúdo."""
    if not os.path.exists(path_arquivo):
        return None

    sha = hashlib.sha256()
    with open(path_arquivo, 'rb') as arquivo:
        while True:
            bloco = arquivo.read(8192)
            if not bloco:
                break
            sha.update(bloco)
    return sha.hexdigest()


def catalogo_foi_atualizado():
    """
    Detecta se o catálogo foi atualizado desde a última checagem em memória.
    Retorna dados úteis para monitoramento e auditoria.
    """
    if not os.path.exists(CATALOGO_FILE):
        return {
            'arquivo_existe': False,
            'foi_atualizado': False,
            'atualizado_em': None,
            'hash_atual': None,
        }

    mtime_atual = os.path.getmtime(CATALOGO_FILE)
    hash_atual = gerar_hash_arquivo(CATALOGO_FILE)

    foi_atualizado = (
        CATALOGO_ESTADO_CACHE['mtime'] is None
        or CATALOGO_ESTADO_CACHE['mtime'] != mtime_atual
        or CATALOGO_ESTADO_CACHE['hash'] != hash_atual
    )

    CATALOGO_ESTADO_CACHE['mtime'] = mtime_atual
    CATALOGO_ESTADO_CACHE['hash'] = hash_atual
    if foi_atualizado:
        CATALOGO_ESTADO_CACHE['atualizado_em'] = datetime.now(TIMEZONE).isoformat()

    return {
        'arquivo_existe': True,
        'foi_atualizado': foi_atualizado,
        'atualizado_em': CATALOGO_ESTADO_CACHE['atualizado_em'],
        'hash_atual': hash_atual,
    }


def obter_ultimo_arquivo_asasys():
    """Lê metadado do último arquivo importado para sincronização automática."""
    if not os.path.exists(ULTIMO_UPLOAD_ASASYS_FILE):
        return None

    try:
        with open(ULTIMO_UPLOAD_ASASYS_FILE, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)
            caminho = dados.get('ultimo_arquivo')
            if caminho and os.path.exists(caminho):
                return caminho
    except (json.JSONDecodeError, OSError):
        return None

    return None


def sincronizar_catalogo_asasys(caminho_arquivo, mapeamento_manual=None):
    """Executa importação ASASYS e retorna relatório padronizado."""
    relatorio = import_asasys_file(
        input_file=caminho_arquivo,
        output_catalog=CATALOGO_FILE,
        config_path=CONFIG_ASASYS_FILE,
        manual_mapping=mapeamento_manual,
        report_path=RELATORIO_IMPORTACAO_FILE,
        interactive_mapping=False,
    )

    estado_catalogo = catalogo_foi_atualizado()

    return {
        'status': 'ok',
        'mensagem': 'Catálogo sincronizado com sucesso.',
        'relatorio_importacao': relatorio,
        'estado_catalogo': estado_catalogo,
    }


def formatar_preco(preco):
    """Formata valor numérico para padrão brasileiro."""
    try:
        preco_float = float(preco)
        return f"R$ {preco_float:.2f}".replace('.', ',')
    except (TypeError, ValueError):
        return str(preco)


def resolver_categoria_por_escolha(escolha, catalogo):
    """Resolve categoria com base em número, id ou nome informado pelo cliente."""
    categorias = catalogo.get('categorias', [])
    escolha_normalizada = normalizar_texto(escolha)

    if not escolha_normalizada:
        return None

    if escolha_normalizada.isdigit():
        indice = int(escolha_normalizada) - 1
        if 0 <= indice < len(categorias):
            return categorias[indice]

    for categoria in categorias:
        categoria_id = normalizar_texto(categoria.get('id', ''))
        categoria_nome = normalizar_texto(categoria.get('nome', ''))

        if escolha_normalizada in {categoria_id, categoria_nome}:
            return categoria

    return None


def montar_menu_categorias(catalogo):
    """Monta texto conversacional com categorias disponíveis."""
    categorias = catalogo.get('categorias', [])

    if not categorias:
        return "No momento, nosso catálogo está em atualização."

    nomes = [categoria.get('nome', categoria.get('id', 'Categoria')) for categoria in categorias]
    lista_categorias = ', '.join(nomes)

    return (
        "Temos várias opções por aqui 😊\n"
        f"Categorias disponíveis: {lista_categorias}.\n"
        "Me diz qual tipo de produto você quer ver e eu te mostro."
    )


def formatar_catalogo_texto(catalogo, categoria=None):
    """Formata o catálogo completo ou de uma categoria para mensagem de texto."""
    categorias = catalogo.get('categorias', [])
    produtos = catalogo.get('produtos', [])

    if not produtos:
        return "No momento, não há produtos cadastrados no catálogo."

    categorias_por_id = {cat.get('id'): cat for cat in categorias}

    if categoria:
        categoria_obj = resolver_categoria_por_escolha(categoria, catalogo)
        if not categoria_obj:
            return (
                "Não encontrei essa categoria no catálogo.\n"
                "Digite *catálogo* para ver as opções disponíveis."
            )

        categoria_id = categoria_obj.get('id')
        nome_categoria = categoria_obj.get('nome', categoria_id)
        produtos_categoria = [p for p in produtos if p.get('categoria') == categoria_id]

        if not produtos_categoria:
            return f"Ainda não temos produtos cadastrados em *{nome_categoria}*."

        linhas = [f"🧾 *{nome_categoria}*", ""]
        for produto in produtos_categoria:
            nome = produto.get('nome', 'Produto sem nome')
            descricao = produto.get('descricao', 'Sem descrição')
            preco = formatar_preco(produto.get('preco', '0'))
            linhas.append(f"• *{nome}*")
            linhas.append(f"  {descricao}")
            linhas.append(f"  💰 {preco}")
            if produto.get('imagem_url'):
                linhas.append(f"  🖼️ {produto['imagem_url']}")
            linhas.append("")

        return '\n'.join(linhas).strip()

    linhas = ["🛍️ *Catálogo Completo - Drogaria Cloe*", ""]

    for categoria_obj in categorias:
        categoria_id = categoria_obj.get('id')
        nome_categoria = categoria_obj.get('nome', categoria_id)
        produtos_categoria = [p for p in produtos if p.get('categoria') == categoria_id]

        if not produtos_categoria:
            continue

        linhas.append(f"*{nome_categoria}*")
        for produto in produtos_categoria:
            nome = produto.get('nome', 'Produto sem nome')
            preco = formatar_preco(produto.get('preco', '0'))
            linhas.append(f"- {nome} — {preco}")
        linhas.append("")

    # Produtos sem categoria conhecida
    categorias_validas = set(categorias_por_id.keys())
    produtos_sem_categoria = [p for p in produtos if p.get('categoria') not in categorias_validas]
    if produtos_sem_categoria:
        linhas.append("*Outros*")
        for produto in produtos_sem_categoria:
            nome = produto.get('nome', 'Produto sem nome')
            preco = formatar_preco(produto.get('preco', '0'))
            linhas.append(f"- {nome} — {preco}")

    return '\n'.join(linhas).strip()


def enviar_catalogo_completo(para_numero):
    """Envia o catálogo completo para o cliente."""
    catalogo = carregar_catalogo()
    texto = formatar_catalogo_texto(catalogo)
    return enviar_mensagem(para_numero, texto)


def enviar_produtos_categoria(para_numero, categoria):
    """Envia apenas os produtos de uma categoria específica."""
    catalogo = carregar_catalogo()
    texto = formatar_catalogo_texto(catalogo, categoria=categoria)
    return enviar_mensagem(para_numero, texto)


def buscar_produto(nome_produto, catalogo=None):
    """Busca produto por nome (busca parcial e sem acentos)."""
    if catalogo is None:
        catalogo = carregar_catalogo()

    termo = normalizar_texto(nome_produto)
    if not termo:
        return []

    resultados = []
    for produto in catalogo.get('produtos', []):
        nome = normalizar_texto(produto.get('nome', ''))
        descricao = normalizar_texto(produto.get('descricao', ''))

        if termo in nome or termo in descricao:
            resultados.append(produto)

    return resultados


def detectar_categoria_na_mensagem(mensagem_normalizada, catalogo):
    """Detecta categoria citada diretamente na mensagem do cliente."""
    if not mensagem_normalizada:
        return None

    mapa_alias = {
        'medicamentos': 'medicamentos',
        'higiene': 'higiene',
        'beleza': 'beleza',
        'infantil': 'infantil',
        'vitamina': 'vitaminas',
        'vitaminas': 'vitaminas',
        'suplementos': 'vitaminas',
    }

    for termo, categoria_id in mapa_alias.items():
        if termo in mensagem_normalizada:
            return resolver_categoria_por_escolha(categoria_id, catalogo)

    for categoria in catalogo.get('categorias', []):
        categoria_id = normalizar_texto(categoria.get('id', ''))
        categoria_nome = normalizar_texto(categoria.get('nome', ''))
        if categoria_id and categoria_id in mensagem_normalizada:
            return categoria
        if categoria_nome and categoria_nome in mensagem_normalizada:
            return categoria

    return None


def formatar_lista_categoria_conversacional(catalogo, categoria_obj, limite=8):
    """Formata produtos de uma categoria sem menu numerado."""
    categoria_id = categoria_obj.get('id')
    nome_categoria = categoria_obj.get('nome', categoria_id or 'categoria')
    produtos = [p for p in catalogo.get('produtos', []) if p.get('categoria') == categoria_id]

    if not produtos:
        return f"No momento não encontrei itens em {nome_categoria}. Quer ver outra categoria? 😊"

    nome_categoria_norm = normalizar_texto(nome_categoria)
    if nome_categoria_norm == 'medicamentos':
        titulo = "Aqui estão alguns medicamentos que temos:"
    elif nome_categoria_norm == 'higiene':
        titulo = "Aqui estão alguns produtos de higiene que temos:"
    elif nome_categoria_norm in {'vitaminas', 'vitaminas e suplementos'}:
        titulo = "Aqui estão algumas vitaminas e suplementos que temos:"
    else:
        titulo = f"Aqui estão alguns itens de {nome_categoria.lower()} que temos:"

    linhas = [titulo, ""]
    for produto in produtos[:limite]:
        nome = produto.get('nome', 'Produto')
        preco = formatar_preco(produto.get('preco'))
        linhas.append(f"▫️ {nome} - {preco}")

    linhas.append("")
    linhas.append("Se quiser, eu te ajudo a encontrar algo mais específico.")
    return '\n'.join(linhas)


def detectar_produto_na_mensagem(mensagem_normalizada, catalogo):
    """Tenta identificar produto específico citado na mensagem."""
    if not mensagem_normalizada:
        return None

    melhor_produto = None
    maior_tamanho_nome = 0

    for produto in catalogo.get('produtos', []):
        nome_normalizado = normalizar_texto(produto.get('nome', ''))
        if not nome_normalizado:
            continue

        if nome_normalizado in mensagem_normalizada:
            tamanho_nome = len(nome_normalizado)
            if tamanho_nome > maior_tamanho_nome:
                melhor_produto = produto
                maior_tamanho_nome = tamanho_nome

    return melhor_produto


def extrair_termo_preco(mensagem_normalizada):
    """Extrai termo de busca para mensagens de preço."""
    gatilhos = ['quanto custa', 'preco de', 'preço de', 'valor de', 'valor do', 'preco do', 'preço do']

    for gatilho in gatilhos:
        if gatilho in mensagem_normalizada:
            termo = mensagem_normalizada.split(gatilho, 1)[1].strip(' ?!.:')
            if termo:
                return termo

    return ''


# ==================== PROMOÇÕES / ENCARTES ====================
def carregar_promocoes():
    """Carrega promoções do arquivo JSON."""
    estrutura_padrao = {'categorias': sorted(list(PROMOCOES_CATEGORIAS)), 'promocoes': []}

    if not os.path.exists(PROMOCOES_FILE):
        return estrutura_padrao

    try:
        with open(PROMOCOES_FILE, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)

        promocoes = dados.get('promocoes', []) if isinstance(dados, dict) else []
        categorias = dados.get('categorias', []) if isinstance(dados, dict) else []

        if not isinstance(promocoes, list):
            promocoes = []
        if not isinstance(categorias, list):
            categorias = []

        categorias_sanitizadas = sorted(set(categorias) | PROMOCOES_CATEGORIAS)
        return {'categorias': categorias_sanitizadas, 'promocoes': promocoes}
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"❌ Erro ao carregar promoções: {str(e)}")
        return estrutura_padrao


def salvar_promocoes(payload):
    """Salva promoções no disco."""
    with open(PROMOCOES_FILE, 'w', encoding='utf-8') as arquivo:
        json.dump(payload, arquivo, ensure_ascii=False, indent=2)


def _data_valida(data_texto):
    if not data_texto:
        return None
    try:
        return datetime.strptime(data_texto, '%Y-%m-%d').date()
    except ValueError:
        return None


def promocao_esta_vigente(promocao, referencia=None):
    """Valida se promoção está ativa e dentro do período."""
    referencia = referencia or datetime.now(TIMEZONE).date()

    if not promocao.get('ativa', False):
        return False

    inicio = _data_valida(promocao.get('data_inicio'))
    fim = _data_valida(promocao.get('data_fim'))

    if inicio and referencia < inicio:
        return False
    if fim and referencia > fim:
        return False

    return bool(promocao.get('url_imagem'))


def listar_promocoes_vigentes(categoria=None):
    """Lista promoções vigentes, opcionalmente por categoria."""
    dados = carregar_promocoes()
    promocoes = dados.get('promocoes', [])

    resultado = []
    for promo in promocoes:
        if categoria and promo.get('categoria') != categoria:
            continue
        if promocao_esta_vigente(promo):
            resultado.append(promo)

    return resultado


def montar_url_imagem_promocao(filename):
    return f"{request.host_url.rstrip('/')}/imagens/promocoes/{filename}"


def enviar_imagem_promocao(para_numero, promocao):
    """Envia uma promoção (imagem + legenda) via WhatsApp Cloud API."""
    if not promocao:
        return None

    titulo = promocao.get('titulo', 'Promoção')
    descricao = promocao.get('descricao', '')
    legenda = titulo if not descricao else f"{titulo}\n{descricao}"

    return enviar_imagem(
        para_numero=para_numero,
        imagem_url=promocao.get('url_imagem'),
        legenda=legenda[:1024]
    )


def obter_promocoes_para_envio():
    """Prioriza encarte semanal e depois outras promoções vigentes."""
    encartes = listar_promocoes_vigentes(categoria='encarte_semanal')
    outras = listar_promocoes_vigentes()

    ids_encarte = {item.get('id') for item in encartes}
    outras_filtradas = [item for item in outras if item.get('id') not in ids_encarte]

    return encartes + outras_filtradas


def detectar_intencao_promocao(mensagem_normalizada):
    """Detecta pedidos de promoções/ofertas/encartes na conversa."""
    gatilhos = {
        'promocao', 'promocoes', 'promoção', 'promoções',
        'oferta', 'ofertas', 'desconto', 'descontos',
        'encarte', 'encartes'
    }
    return any(termo in mensagem_normalizada for termo in gatilhos)


def mensagem_catalogo_temporariamente_indisponivel():
    """Mensagem padrão - sempre redireciona para atendente (sem exibição de preços)."""
    return (
        "Para consultar produtos, disponibilidade e valores, por favor fale com nossa equipe! 😊\n\n"
        "Digite 'atendente' ou me conte o que você precisa que te ajudo a conectar com um farmacêutico!"
    )


def enviar_imagem(para_numero, imagem_url, legenda=None):
    """Envia imagem via WhatsApp Cloud API (uso futuro no catálogo)."""
    if not imagem_url:
        logger.warning("⚠️ enviar_imagem chamado sem URL de imagem")
        return None

    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": para_numero,
        "type": "image",
        "image": {
            "link": imagem_url
        }
    }

    if legenda:
        payload['image']['caption'] = legenda

    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            logger.info(f"✅ Imagem enviada para {para_numero}")
        else:
            logger.error(f"❌ Erro ao enviar imagem: {response.text}")
        return response
    except Exception as e:
        logger.error(f"❌ Exceção ao enviar imagem: {str(e)}")
        return None


def extrair_nome_perfil_whatsapp(value, numero_cliente):
    """Tenta extrair nome do perfil WhatsApp do payload recebido."""
    contatos = value.get('contacts', []) if isinstance(value, dict) else []

    for contato in contatos:
        if contato.get('wa_id') != numero_cliente:
            continue

        profile = contato.get('profile', {}) if isinstance(contato, dict) else {}
        nome = (profile.get('name') or '').strip()
        if nome:
            return nome

    return None


def processar_fluxo_fora_horario(numero_cliente, mensagem, nome_cliente=None):
    """Controla aviso inicial fora do horário e registro de pedidos."""
    if not cliente_ja_recebeu_aviso_fora_horario(numero_cliente):
        registrar_evento_fora_horario(
            numero=numero_cliente,
            tipo='aviso_fora_horario',
            nome_cliente=nome_cliente,
            status='aviso_enviado'
        )
        return obter_mensagem_fora_horario(nome_cliente=nome_cliente)

    registrar_pedido_fora_horario(numero_cliente, mensagem, nome_cliente=nome_cliente)
    logger.info("📝 Pedido fora do horário salvo | número=%s", numero_cliente)
    return "Anotado! Vamos te retornar assim que possível! 💚"


# ==================== WEBHOOK VERIFICATION ====================
@app.route('/webhook', methods=['GET'])
@app.route('/webhook/whatsapp', methods=['GET'])
def webhook_verify():
    """
    Verificação do webhook pela Meta.
    A Meta envia um desafio que deve ser respondido.
    """
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    if mode == 'subscribe' and token == VERIFY_TOKEN:
        logger.info("✅ Webhook verificado com sucesso!")
        return challenge, 200
    else:
        logger.warning("❌ Falha na verificação do webhook")
        return 'Forbidden', 403


# ==================== RECEBER MENSAGENS ====================
@app.route('/webhook', methods=['POST'])
@app.route('/webhook/whatsapp', methods=['POST'])
def webhook_receive():
    """
    Recebe mensagens do WhatsApp enviadas pela Meta.
    Primeiro aplica as regras de horário e só permite atendimento humano
    quando estiver dentro do expediente.
    """
    try:
        data = request.get_json()
        logger.info(f"📩 Mensagem recebida: {data}")

        # Verificar se há mensagens na requisição
        if not data.get('entry'):
            return jsonify({'status': 'ok'}), 200

        for entry in data['entry']:
            for change in entry.get('changes', []):
                value = change.get('value', {})

                # Verificar se há mensagens
                if 'messages' not in value:
                    continue

                for message in value['messages']:
                    # Extrair informações da mensagem
                    from_number = message['from']
                    message_id = message['id']
                    message_type = message['type']
                    nome_cliente = extrair_nome_perfil_whatsapp(value, from_number)

                    # Processar apenas mensagens de texto
                    if message_type == 'text':
                        text_received = message['text']['body']
                        logger.info(f"💬 Mensagem de {from_number}: {text_received}")

                        em_horario = esta_em_horario_atendimento()

                        # 📊 Sincronizar mensagem recebida com o Dashboard
                        sincronizar_dashboard('message', {
                            'clientName': nome_cliente or from_number,
                            'phone': from_number,
                            'message': text_received,
                            'status': 'recebida',
                            'withinHours': em_horario
                        })

                        # NOVA PRIORIDADE: horário primeiro
                        if not em_horario:
                            resposta = processar_fluxo_fora_horario(
                                numero_cliente=from_number,
                                mensagem=text_received,
                                nome_cliente=nome_cliente
                            )
                            # 📊 Sincronizar pedido fora de horário
                            sincronizar_dashboard('order', {
                                'clientName': nome_cliente or from_number,
                                'phone': from_number,
                                'message': text_received
                            })
                        else:
                            # DENTRO DO HORÁRIO: decidir entre atendente humano ou chatbot padrão
                            if detectar_solicitacao_humano(text_received):
                                resposta = processar_solicitacao_atendimento_humano(from_number, text_received)
                            else:
                                resposta = processar_mensagem_atendimento(text_received, from_number)

                        # Enviar resposta (texto e, quando aplicável, imagens de promoção)
                        texto_resposta_enviada = ''
                        if isinstance(resposta, dict):
                            texto_resposta = resposta.get('texto')
                            if texto_resposta:
                                enviar_mensagem(from_number, texto_resposta)
                                texto_resposta_enviada = texto_resposta

                            for promocao in resposta.get('promocoes', []):
                                enviar_imagem_promocao(from_number, promocao)
                        elif isinstance(resposta, str) and resposta.strip():
                            enviar_mensagem(from_number, resposta)
                            texto_resposta_enviada = resposta

                        # 📊 Sincronizar resposta enviada com o Dashboard
                        if texto_resposta_enviada:
                            sincronizar_dashboard('response', {
                                'phone': from_number,
                                'message': texto_resposta_enviada,
                                'withinHours': em_horario
                            })

                    # Marcar mensagem como lida
                    marcar_como_lida(message_id)

        return jsonify({'status': 'ok'}), 200

    except Exception as e:
        logger.error(f"❌ Erro ao processar mensagem: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ==================== LÓGICA DE ATENDIMENTO ====================
def processar_mensagem_atendimento(mensagem, numero_cliente):
    """Processa mensagens em horário de atendimento com conversa natural."""
    mensagem_original = (mensagem or '').strip()
    mensagem_normalizada = normalizar_texto(mensagem_original)

    if not mensagem_normalizada:
        return "Pode me mandar sua dúvida? 😊 Estou aqui para te ajudar!"

    # Saudações
    if mensagem_normalizada in {'oi', 'ola', 'olá', 'oii', 'oiii'}:
        return "Olá! 😊 Tudo bem? Como posso te ajudar hoje?"
    if 'bom dia' in mensagem_normalizada:
        return "Bom dia! ☀️ Em que posso ser útil?"
    if 'boa tarde' in mensagem_normalizada:
        return "Boa tarde! 🌤️ Como posso ajudar?"
    if 'boa noite' in mensagem_normalizada:
        return "Boa noite! 🌙 Estou aqui para te atender!"

    # Respostas gerais
    if any(termo in mensagem_normalizada for termo in ['obrigado', 'obrigada', 'valeu', 'agradeco', 'agradeço']):
        return "Por nada! 😊 Qualquer coisa é só chamar!"

    if any(termo in mensagem_normalizada for termo in ['tchau', 'ate logo', 'até logo', 'falou', 'ate mais', 'até mais']):
        return "Até logo! 💚 Volte sempre!"

    # Horário e funcionamento
    if any(termo in mensagem_normalizada for termo in ['horario', 'horário', 'que horas', 'esta aberto', 'está aberto', 'funcionamento']):
        return (
            "Nosso horário é:\n"
            "Segunda a sexta: 8h às 20h\n"
            "Sábado: 9h às 20h\n"
            "Domingos e feriados: 9h às 14h.\n"
            "Se quiser, também te ajudo a encontrar um produto agora 😊"
        )

    # PROMOÇÕES / ENCARTES
    if detectar_intencao_promocao(mensagem_normalizada):
        promocoes = obter_promocoes_para_envio()

        if promocoes:
            return {
                'texto': "Olha só nossas promoções desta semana! 🎉",
                'promocoes': promocoes,
            }

        return (
            "No momento estamos atualizando nossos encartes 😊 "
            "Digite 'atendente' que te conecto com nossa equipe para consultar as ofertas atuais."
        )

    # PRODUTOS E PREÇOS - SEMPRE REDIRECIONA PARA ATENDENTE
    # Sistema não informa valores - todos os pedidos vão para atendimento humano
    if any(termo in mensagem_normalizada for termo in [
        'catalogo', 'catálogo', 'produtos', 'produto', 'precos', 'preços', 'preco', 'preço',
        'o que voces vendem', 'o que vocês vendem', 'quanto custa', 'quanto é', 'quanto fica',
        'preco de', 'preço de', 'valor de', 'valor do', 'preco do', 'quanto ta', 'quanto está',
        'medicamento', 'medicamentos', 'remedio', 'remédios', 'remedios', 'tem ', 'vende',
        'dipirona', 'paracetamol', 'dorflex', 'buscopan', 'ibuprofeno',  # exemplos de medicamentos comuns
        'vitamina', 'shampoo', 'sabonete', 'fralda', 'creme',  # outros produtos
        'disponibilidade', 'disponivel', 'disponível', 'estoque'
    ]):
        return mensagem_catalogo_temporariamente_indisponivel()

    # Pedido/compra
    if any(termo in mensagem_normalizada for termo in ['pedido', 'comprar', 'compra', 'entrega']):
        return (
            "Perfeito! Me conte o que você precisa (ou envie a foto da receita 📸) "
            "que vou te conectar com nossa equipe para finalizar seu pedido! 😊"
        )

    return (
        "Desculpa, não entendi bem 😅 Pode me explicar melhor o que você precisa? "
        "Estou aqui para ajudar!"
    )


# ==================== ENVIAR MENSAGENS ====================
def enviar_mensagem(para_numero, texto):
    """Envia mensagem de texto via WhatsApp Cloud API"""
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": para_numero,
        "type": "text",
        "text": {
            "body": texto
        }
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            logger.info(f"✅ Mensagem enviada para {para_numero}")
        else:
            logger.error(f"❌ Erro ao enviar mensagem: {response.text}")
        return response
    except Exception as e:
        logger.error(f"❌ Exceção ao enviar mensagem: {str(e)}")
        return None


def marcar_como_lida(message_id):
    """Marca mensagem como lida"""
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id
    }

    try:
        requests.post(url, json=payload, headers=headers)
    except Exception as e:
        logger.error(f"❌ Erro ao marcar como lida: {str(e)}")


# ==================== ENDPOINTS DE TESTE ====================
@app.route('/health', methods=['GET'])
def health_check():
    """Verifica se o servidor está funcionando"""
    now = datetime.now(TIMEZONE)
    return jsonify({
        'status': 'ok',
        'horario_atual': now.strftime('%Y-%m-%d %H:%M:%S'),
        'em_atendimento': esta_em_horario_atendimento(),
        'timezone': 'America/Sao_Paulo'
    }), 200


@app.route('/test-horario', methods=['GET'])
def test_horario():
    """Testa a verificação de horário"""
    now = datetime.now(TIMEZONE)
    em_horario = esta_em_horario_atendimento()

    return jsonify({
        'horario_atual': now.strftime('%Y-%m-%d %H:%M:%S (%A)'),
        'em_horario_atendimento': em_horario,
        'mensagem': 'Pode atender' if em_horario else obter_mensagem_fora_horario()
    }), 200


@app.route('/solicitacoes', methods=['GET'])
def listar_solicitacoes():
    """Lista todas as solicitações de atendimento humano salvas."""
    if not os.path.exists(SOLICITACOES_FILE):
        return jsonify({'total': 0, 'solicitacoes': []}), 200

    try:
        with open(SOLICITACOES_FILE, 'r', encoding='utf-8') as arquivo:
            solicitacoes = json.load(arquivo)
            if not isinstance(solicitacoes, list):
                solicitacoes = []
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"❌ Erro ao ler solicitações: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

    return jsonify({
        'total': len(solicitacoes),
        'solicitacoes': solicitacoes
    }), 200


@app.route('/test-deteccao-humano', methods=['POST'])
def test_deteccao_humano():
    """Testa detecção de solicitação de atendimento humano."""
    payload = request.get_json(silent=True) or {}
    mensagem = payload.get('mensagem', '')

    return jsonify({
        'mensagem': mensagem,
        'solicitacao_humano': detectar_solicitacao_humano(mensagem)
    }), 200


@app.route('/upload-catalogo', methods=['POST'])
def upload_catalogo_asasys():
    """
    Faz upload de CSV/XLS/XLSX exportado do ASASYS e sincroniza o catálogo.
    Campo esperado (multipart/form-data): arquivo
    """
    try:
        arquivo = request.files.get('arquivo')
        if not arquivo or not arquivo.filename:
            return jsonify({'status': 'error', 'message': "Envie o arquivo no campo 'arquivo'."}), 400

        nome_seguro = secure_filename(arquivo.filename)
        ext = os.path.splitext(nome_seguro)[1].lower()
        if ext not in {'.csv', '.xlsx', '.xls'}:
            return jsonify({'status': 'error', 'message': 'Formato inválido. Use CSV, XLSX ou XLS.'}), 400

        timestamp = datetime.now(TIMEZONE).strftime('%Y%m%d_%H%M%S')
        caminho_arquivo = os.path.join(UPLOAD_DIR, f"{timestamp}_{nome_seguro}")
        arquivo.save(caminho_arquivo)

        mapeamento_manual = {}
        raw_mapping = request.form.get('mapeamento')
        if raw_mapping:
            try:
                mapeamento_manual = json.loads(raw_mapping)
                if not isinstance(mapeamento_manual, dict):
                    return jsonify({'status': 'error', 'message': "'mapeamento' deve ser um JSON objeto."}), 400
            except json.JSONDecodeError:
                return jsonify({'status': 'error', 'message': "JSON inválido em 'mapeamento'."}), 400

        resultado = sincronizar_catalogo_asasys(caminho_arquivo, mapeamento_manual=mapeamento_manual)
        resultado['arquivo_recebido'] = {
            'nome_original': arquivo.filename,
            'nome_salvo': os.path.basename(caminho_arquivo),
            'caminho': caminho_arquivo,
        }

        return jsonify(resultado), 200

    except Exception as e:
        logger.error(f"❌ Erro no upload de catálogo ASASYS: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/sincronizar-asasys', methods=['GET'])
def sincronizar_asasys():
    """
    Sincroniza o catálogo com base no último arquivo enviado
    ou em um caminho informado via querystring (?arquivo=/caminho/arquivo.csv).
    """
    try:
        arquivo_param = request.args.get('arquivo', '').strip()
        caminho_arquivo = arquivo_param or obter_ultimo_arquivo_asasys()

        if not caminho_arquivo:
            return jsonify({
                'status': 'error',
                'message': 'Nenhum arquivo disponível para sincronização. Faça upload em /upload-catalogo.',
            }), 400

        if not os.path.exists(caminho_arquivo):
            return jsonify({
                'status': 'error',
                'message': f'Arquivo não encontrado para sincronização: {caminho_arquivo}',
            }), 404

        resultado = sincronizar_catalogo_asasys(caminho_arquivo)
        resultado['arquivo_sincronizado'] = caminho_arquivo

        return jsonify(resultado), 200

    except Exception as e:
        logger.error(f"❌ Erro na sincronização ASASYS: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/catalogo', methods=['GET'])
def visualizar_catalogo():
    """Exibe o catálogo no navegador em formato JSON e texto."""
    catalogo = carregar_catalogo()
    categoria = request.args.get('categoria', '').strip()
    busca = request.args.get('busca', '').strip()

    if busca:
        resultados = buscar_produto(busca, catalogo)
        return jsonify({
            'busca': busca,
            'total_encontrado': len(resultados),
            'resultados': resultados,
            'estado_catalogo': catalogo_foi_atualizado()
        }), 200

    texto = formatar_catalogo_texto(catalogo, categoria=categoria if categoria else None)

    return jsonify({
        'categoria_filtrada': categoria or None,
        'total_categorias': len(catalogo.get('categorias', [])),
        'total_produtos': len(catalogo.get('produtos', [])),
        'texto_formatado': texto,
        'catalogo': catalogo,
        'estado_catalogo': catalogo_foi_atualizado()
    }), 200


@app.route('/admin/promocoes-ui', methods=['GET'])
def admin_promocoes_ui():
    """Serve interface simples para gestão de promoções."""
    return send_from_directory(BASE_DIR, 'admin_promocoes.html')


@app.route('/admin/promocoes', methods=['GET'])
def listar_promocoes_admin():
    """Lista todas as promoções cadastradas."""
    return jsonify(carregar_promocoes()), 200


@app.route('/admin/adicionar-promocao', methods=['POST'])
def adicionar_promocao_admin():
    """Adiciona promoção manualmente por JSON ou form-data."""
    payload = request.get_json(silent=True) or request.form.to_dict()

    titulo = (payload.get('titulo') or '').strip()
    descricao = (payload.get('descricao') or '').strip()
    url_imagem = (payload.get('url_imagem') or '').strip()
    categoria = (payload.get('categoria') or 'promocao').strip()
    ativa_raw = payload.get('ativa', True)
    data_inicio = (payload.get('data_inicio') or '').strip()
    data_fim = (payload.get('data_fim') or '').strip()

    if not titulo:
        return jsonify({'status': 'error', 'message': 'Campo obrigatório: titulo'}), 400

    if not url_imagem:
        return jsonify({'status': 'error', 'message': 'Campo obrigatório: url_imagem'}), 400

    if categoria not in PROMOCOES_CATEGORIAS:
        return jsonify({
            'status': 'error',
            'message': f"Categoria inválida. Use: {', '.join(sorted(PROMOCOES_CATEGORIAS))}"
        }), 400

    inicio_validado = _data_valida(data_inicio) if data_inicio else None
    fim_validado = _data_valida(data_fim) if data_fim else None

    if data_inicio and not inicio_validado:
        return jsonify({'status': 'error', 'message': 'data_inicio inválida. Use YYYY-MM-DD'}), 400
    if data_fim and not fim_validado:
        return jsonify({'status': 'error', 'message': 'data_fim inválida. Use YYYY-MM-DD'}), 400
    if inicio_validado and fim_validado and inicio_validado > fim_validado:
        return jsonify({'status': 'error', 'message': 'data_inicio não pode ser maior que data_fim'}), 400

    ativa = str(ativa_raw).lower() in {'true', '1', 'sim', 'yes'} if isinstance(ativa_raw, str) else bool(ativa_raw)

    dados = carregar_promocoes()
    nova_promocao = {
        'id': uuid.uuid4().hex,
        'titulo': titulo,
        'descricao': descricao,
        'url_imagem': url_imagem,
        'categoria': categoria,
        'ativa': ativa,
        'data_inicio': data_inicio or None,
        'data_fim': data_fim or None,
        'criado_em': datetime.now(TIMEZONE).isoformat()
    }

    dados['promocoes'].append(nova_promocao)
    salvar_promocoes(dados)

    return jsonify({'status': 'ok', 'promocao': nova_promocao}), 201


@app.route('/admin/promocao/<promocao_id>/ativar', methods=['PUT'])
def ativar_promocao_admin(promocao_id):
    """Ativa ou desativa uma promoção por ID."""
    dados = carregar_promocoes()
    payload = request.get_json(silent=True) or {}

    for promocao in dados.get('promocoes', []):
        if promocao.get('id') == promocao_id:
            if 'ativa' in payload:
                ativa = bool(payload.get('ativa'))
            else:
                ativa = not bool(promocao.get('ativa', False))

            promocao['ativa'] = ativa
            promocao['atualizado_em'] = datetime.now(TIMEZONE).isoformat()
            salvar_promocoes(dados)

            return jsonify({'status': 'ok', 'promocao': promocao}), 200

    return jsonify({'status': 'error', 'message': 'Promoção não encontrada'}), 404


@app.route('/admin/promocao/<promocao_id>', methods=['DELETE'])
def deletar_promocao_admin(promocao_id):
    """Remove uma promoção por ID."""
    dados = carregar_promocoes()
    promocoes = dados.get('promocoes', [])

    restante = [item for item in promocoes if item.get('id') != promocao_id]
    if len(restante) == len(promocoes):
        return jsonify({'status': 'error', 'message': 'Promoção não encontrada'}), 404

    dados['promocoes'] = restante
    salvar_promocoes(dados)
    return jsonify({'status': 'ok', 'message': 'Promoção removida com sucesso'}), 200


@app.route('/admin/upload-imagem', methods=['POST'])
def upload_imagem_promocao():
    """Upload de imagem de promoção (max 5MB, jpg/jpeg/png/webp)."""
    arquivo = request.files.get('imagem')

    if not arquivo or not arquivo.filename:
        return jsonify({'status': 'error', 'message': "Envie o arquivo no campo 'imagem'."}), 400

    nome_original = secure_filename(arquivo.filename)
    ext = os.path.splitext(nome_original)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return jsonify({'status': 'error', 'message': 'Formato inválido. Use JPG, JPEG, PNG ou WEBP.'}), 400

    nome_salvo = f"{datetime.now(TIMEZONE).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:10]}{ext}"
    caminho = os.path.join(PROMOCOES_UPLOAD_DIR, nome_salvo)
    arquivo.save(caminho)

    url_imagem = montar_url_imagem_promocao(nome_salvo)

    return jsonify({
        'status': 'ok',
        'arquivo': {
            'nome_original': arquivo.filename,
            'nome_salvo': nome_salvo,
            'caminho': caminho,
            'url': url_imagem,
        }
    }), 201


@app.route('/imagens/promocoes/<path:filename>', methods=['GET'])
def servir_imagem_promocao(filename):
    """Serve imagens de promoções salvas localmente."""
    return send_from_directory(PROMOCOES_UPLOAD_DIR, filename)


# ==================== INICIALIZAÇÃO ====================
if __name__ == '__main__':
    # IMPORTANTE: Para produção, use um servidor WSGI como Gunicorn
    # Exemplo: gunicorn -w 4 -b 0.0.0.0:8000 app:app

    logger.info("🚀 Servidor WhatsApp Webhook iniciado!")
    logger.info(f"📍 URL de callback: https://drogariacloe.com/webhook/whatsapp")
    logger.info(f"🔐 Token de verificação: {VERIFY_TOKEN}")

    # Desenvolvimento
    app.run(host='0.0.0.0', port=8000, debug=True)
