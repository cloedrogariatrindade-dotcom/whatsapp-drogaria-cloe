#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WhatsApp Business API Webhook - Drogaria Cloe
Sistema de automação com regras de horário de atendimento
"""

from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
import requests
import logging
from datetime import datetime
import pytz
import os
import json
import hashlib
import unicodedata

from importar_asasys import import_asasys_file

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ==================== CONFIGURAÇÕES ====================
# IMPORTANTE: Preencha estas variáveis com seus dados
VERIFY_TOKEN = "_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ"
WHATSAPP_TOKEN = "COLE_SEU_TOKEN_AQUI"  # Token que você copiou da Meta
PHONE_NUMBER_ID = "111747642811588"  # ID do número que apareceu na tela

# Fuso horário
TIMEZONE = pytz.timezone('America/Sao_Paulo')

# Arquivo para registrar solicitações de atendimento humano
SOLICITACOES_FILE = '/tmp/solicitacoes_atendimento.json'

# Catálogo de produtos
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOGO_FILE = os.path.join(BASE_DIR, 'catalogo_produtos.json')
CONFIG_ASASYS_FILE = os.path.join(BASE_DIR, 'config_asasys.json')
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads_asasys')
ULTIMO_UPLOAD_ASASYS_FILE = os.path.join(BASE_DIR, 'ultimo_upload_asasys.json')
RELATORIO_IMPORTACAO_FILE = os.path.join(BASE_DIR, 'relatorio_importacao_asasys.json')

os.makedirs(UPLOAD_DIR, exist_ok=True)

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


def obter_mensagem_fora_horario():
    """Retorna a mensagem padrão para fora do horário"""
    return (
        "Agora estamos fora do horário de atendimento. "
        "Atendemos de segunda a sexta de 8h às 20h, sábado de 9h às 20h, "
        "e domingos e feriados de 9h às 14h. "
        "Deixe sua mensagem que retornamos assim que possível 💚"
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


# ==================== WEBHOOK VERIFICATION ====================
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

                    # Processar apenas mensagens de texto
                    if message_type == 'text':
                        text_received = message['text']['body']
                        logger.info(f"💬 Mensagem de {from_number}: {text_received}")

                        # NOVA PRIORIDADE: horário primeiro
                        if not esta_em_horario_atendimento():
                            # FORA DO HORÁRIO: sempre mensagem padrão (ignora pedido de atendente)
                            resposta = obter_mensagem_fora_horario()
                        else:
                            # DENTRO DO HORÁRIO: decidir entre atendente humano ou chatbot padrão
                            if detectar_solicitacao_humano(text_received):
                                resposta = processar_solicitacao_atendimento_humano(from_number, text_received)
                            else:
                                resposta = processar_mensagem_atendimento(text_received, from_number)

                        # Enviar resposta
                        enviar_mensagem(from_number, resposta)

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
    catalogo = carregar_catalogo()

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

    categoria_detectada = detectar_categoria_na_mensagem(mensagem_normalizada, catalogo)

    # Catálogo conversacional
    if any(termo in mensagem_normalizada for termo in ['catalogo', 'catálogo', 'produtos', 'precos', 'preços', 'o que voces vendem', 'o que vocês vendem']):
        if categoria_detectada:
            return formatar_lista_categoria_conversacional(catalogo, categoria_detectada)

        return (
            "Temos diversos produtos! Me conta o que você está procurando? "
            "Pode ser medicamento, produtos de higiene, beleza, infantil, vitaminas... qual te interessa?"
        )

    if categoria_detectada:
        return formatar_lista_categoria_conversacional(catalogo, categoria_detectada)

    # Consulta de preço específica
    if any(termo in mensagem_normalizada for termo in ['quanto custa', 'preco de', 'valor de', 'valor do', 'preco do']):
        termo_preco = extrair_termo_preco(mensagem_normalizada)
        resultados = buscar_produto(termo_preco, catalogo) if termo_preco else []

        if resultados:
            produto = resultados[0]
            return (
                f"{produto.get('nome', 'Esse produto')} está por {formatar_preco(produto.get('preco'))}. "
                "Se quiser, eu já separo para você 😊"
            )

        return "Não achei esse item no momento 😕 Se quiser, me diga o nome completo que eu procuro de novo."

    # Busca de produto por menção direta
    if mensagem_normalizada not in {'remedio', 'remedios', 'medicamento', 'medicamentos', 'dipirona'}:
        produto_citado = detectar_produto_na_mensagem(mensagem_normalizada, catalogo)
        if not produto_citado and len(mensagem_normalizada.split()) <= 4:
            resultados_rapidos = buscar_produto(mensagem_original, catalogo)
            produto_citado = resultados_rapidos[0] if resultados_rapidos else None

        if produto_citado:
            return (
                f"Temos sim! {produto_citado.get('nome', 'Esse produto')} está {formatar_preco(produto_citado.get('preco'))}. "
                "Quer que eu separe para você? 😊"
            )

    # Intenção de medicamentos
    if any(termo in mensagem_normalizada for termo in ['remedio', 'remedios', 'medicamento', 'medicamentos', 'dipirona']):
        return "Claro! Qual medicamento você precisa? Pode me passar o nome ou a foto da receita 📸"

    # Pedido/compra
    if any(termo in mensagem_normalizada for termo in ['pedido', 'comprar', 'compra', 'entrega']):
        return (
            "Perfeito! Me manda os produtos que você precisa (ou a foto da receita 📸) "
            "que eu te ajudo com o pedido."
        )

    # Busca explícita
    if mensagem_normalizada.startswith('buscar '):
        termo_busca = mensagem_original[7:].strip()
        resultados = buscar_produto(termo_busca, catalogo)

        if resultados:
            linhas = [f"Encontrei estes itens para {termo_busca}:", ""]
            for produto in resultados[:8]:
                linhas.append(f"▫️ {produto.get('nome', 'Produto')} - {formatar_preco(produto.get('preco'))}")
            linhas.append("")
            linhas.append("Se quiser, eu já te ajudo com o pedido 🙂")
            return '\n'.join(linhas)

        return f"Ainda não encontrei {termo_busca} no catálogo. Quer que eu te mostre opções parecidas?"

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


# ==================== INICIALIZAÇÃO ====================
if __name__ == '__main__':
    # IMPORTANTE: Para produção, use um servidor WSGI como Gunicorn
    # Exemplo: gunicorn -w 4 -b 0.0.0.0:8000 app:app

    logger.info("🚀 Servidor WhatsApp Webhook iniciado!")
    logger.info(f"📍 URL de callback: https://drogariacloe.com/webhook/whatsapp")
    logger.info(f"🔐 Token de verificação: {VERIFY_TOKEN}")

    # Desenvolvimento
    app.run(host='0.0.0.0', port=8000, debug=True)
