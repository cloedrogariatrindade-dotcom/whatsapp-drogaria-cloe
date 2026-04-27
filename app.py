#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WhatsApp Business API Webhook - Drogaria Cloe
Sistema de automação com regras de horário de atendimento
"""

from flask import Flask, request, jsonify
import requests
import logging
from datetime import datetime
import pytz
import os
import json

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

# Frase padrão para manter opção de atendimento humano em todas as respostas
OPCAO_ATENDENTE = "\n\nDigite 3 para falar com atendente"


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
        "Nosso horário de atendimento é de segunda a sexta de 8h às 20h, "
        "sábado de 9h às 20h, domingos e feriados de 9h às 14h. "
        "Retornaremos sua mensagem assim que possível."
        f"{OPCAO_ATENDENTE}"
    )


# ==================== ATENDIMENTO HUMANO ====================
def detectar_solicitacao_humano(mensagem):
    """Detecta quando o cliente solicita atendimento humano."""
    if not mensagem:
        return False

    mensagem_normalizada = " ".join(mensagem.lower().strip().split())

    # Prioridade para atalho direto no menu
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
    """Processa solicitação de atendimento humano com prioridade máxima."""
    em_horario = esta_em_horario_atendimento()
    status = 'pendente_dentro_horario' if em_horario else 'pendente_fora_horario'

    registro = salvar_solicitacao_atendimento(
        numero=numero_cliente,
        mensagem=mensagem,
        status=status
    )

    notificar_atendente(numero_cliente, mensagem, registro)

    logger.info(
        "🙋 Solicitação de atendimento humano registrada | número=%s | em_horario=%s",
        numero_cliente,
        em_horario
    )

    if em_horario:
        return (
            "Entendi! Vou encaminhar seu atendimento para um atendente humano. "
            "Um farmacêutico entrará em contato com você em breve. ⏳"
            f"{OPCAO_ATENDENTE}"
        )

    return (
        "Entendi! Registramos sua solicitação de atendimento humano. "
        "No momento estamos fora do horário, mas um atendente retornará no próximo expediente. ⏰"
        f"{OPCAO_ATENDENTE}"
    )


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
    Processa solicitação de atendimento humano com prioridade máxima,
    depois aplica as regras de horário.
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

                        # PRIORIDADE MÁXIMA: solicitação de atendimento humano
                        if detectar_solicitacao_humano(text_received):
                            resposta = processar_solicitacao_atendimento_humano(from_number, text_received)
                        else:
                            # Fluxo padrão de horário
                            if esta_em_horario_atendimento():
                                # DENTRO DO HORÁRIO: Responder normalmente
                                resposta = processar_mensagem_atendimento(text_received, from_number)
                            else:
                                # FORA DO HORÁRIO: Mensagem automática
                                resposta = obter_mensagem_fora_horario()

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
    """
    Processa a mensagem dentro do horário de atendimento.

    CUSTOMIZE AQUI: Adicione sua lógica de chatbot/respostas automáticas
    """
    mensagem_lower = mensagem.lower().strip()

    # Exemplos de respostas automáticas
    if any(palavra in mensagem_lower for palavra in ['oi', 'olá', 'ola', 'bom dia', 'boa tarde', 'boa noite']):
        return (
            "Olá! Bem-vindo à Drogaria Cloe! 😊\n\n"
            "Como posso te ajudar hoje?\n\n"
            "1️⃣ Consultar medicamentos\n"
            "2️⃣ Fazer pedido\n"
            "3️⃣ Falar com atendente\n"
            "4️⃣ Horário e endereço"
            f"{OPCAO_ATENDENTE}"
        )

    elif '1' in mensagem_lower or 'medicamento' in mensagem_lower:
        return (
            "Para consultar medicamentos, me informe:\n"
            "• Nome do medicamento\n"
            "• Ou envie a foto da receita 📸"
            f"{OPCAO_ATENDENTE}"
        )

    elif '2' in mensagem_lower or 'pedido' in mensagem_lower:
        return (
            "Para fazer um pedido:\n"
            "• Me envie a lista de medicamentos\n"
            "• Ou a foto da receita 📸\n\n"
            "Entregas em até 30 minutos! 🚀"
            f"{OPCAO_ATENDENTE}"
        )

    elif '3' in mensagem_lower or 'atendente' in mensagem_lower:
        return (
            "Você será atendido por um de nossos farmacêuticos em breve. ⏳\n"
            "Por favor, aguarde um momento..."
            f"{OPCAO_ATENDENTE}"
        )

    elif '4' in mensagem_lower or 'horário' in mensagem_lower or 'endereço' in mensagem_lower:
        return (
            "📍 *Drogaria Cloe*\n\n"
            "⏰ *Horário de atendimento:*\n"
            "Segunda a Sexta: 8h às 20h\n"
            "Sábado: 9h às 20h\n"
            "Domingo e Feriados: 9h às 14h\n\n"
            "📞 Telefone: (XX) XXXX-XXXX\n"
            "📍 Endereço: [Seu endereço aqui]"
            f"{OPCAO_ATENDENTE}"
        )

    else:
        # Resposta padrão para mensagens não reconhecidas
        return (
            "Recebi sua mensagem! 📩\n\n"
            "Um de nossos atendentes responderá em breve.\n\n"
            "Se preferir, escolha uma opção:\n"
            "1️⃣ Medicamentos\n"
            "2️⃣ Fazer pedido\n"
            "3️⃣ Atendente\n"
            "4️⃣ Horário e endereço"
            f"{OPCAO_ATENDENTE}"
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


# ==================== INICIALIZAÇÃO ====================
if __name__ == '__main__':
    # IMPORTANTE: Para produção, use um servidor WSGI como Gunicorn
    # Exemplo: gunicorn -w 4 -b 0.0.0.0:8000 app:app

    logger.info("🚀 Servidor WhatsApp Webhook iniciado!")
    logger.info(f"📍 URL de callback: https://drogariacloe.com/webhook/whatsapp")
    logger.info(f"🔐 Token de verificação: {VERIFY_TOKEN}")

    # Desenvolvimento
    app.run(host='0.0.0.0', port=8000, debug=True)
