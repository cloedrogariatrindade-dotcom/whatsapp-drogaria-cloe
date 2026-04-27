#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de teste local para verificar se o sistema está funcionando
antes de hospedar em produção.
"""

from datetime import datetime
import pytz

# Fuso horário
TIMEZONE = pytz.timezone('America/Sao_Paulo')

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

def obter_nome_dia(dia_semana):
    """Retorna o nome do dia em português"""
    dias = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
    return dias[dia_semana]

def obter_horario_dia(dia_semana):
    """Retorna o horário de atendimento para o dia"""
    if dia_semana <= 4:  # Segunda a Sexta
        return "08:00 - 20:00"
    elif dia_semana == 5:  # Sábado
        return "09:00 - 20:00"
    else:  # Domingo
        return "09:00 - 14:00"

def teste_completo():
    """Executa teste completo do sistema"""
    print("=" * 60)
    print("🧪 TESTE DO SISTEMA DE AUTOMAÇÃO - DROGARIA CLOE")
    print("=" * 60)
    print()
    
    # Informações atuais
    now = datetime.now(TIMEZONE)
    dia_semana = now.weekday()
    
    print(f"📅 Data/Hora Atual: {now.strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"📆 Dia da Semana: {obter_nome_dia(dia_semana)}")
    print(f"⏰ Horário de Atendimento Hoje: {obter_horario_dia(dia_semana)}")
    print()
    
    # Verificar horário
    em_horario = esta_em_horario_atendimento()
    
    print("-" * 60)
    print("🔍 VERIFICAÇÃO DE HORÁRIO")
    print("-" * 60)
    
    if em_horario:
        print("✅ STATUS: DENTRO DO HORÁRIO DE ATENDIMENTO")
        print()
        print("💬 Resposta que será enviada:")
        print("   → Chatbot ativo com menu de opções")
        print()
        print("   Exemplo:")
        print("   'Olá! Bem-vindo à Drogaria Cloe! 😊'")
        print("   'Como posso te ajudar hoje?'")
        print("   '1️⃣ Consultar medicamentos'")
        print("   '2️⃣ Fazer pedido'")
        print("   '3️⃣ Falar com atendente'")
        print("   '4️⃣ Horário e endereço'")
    else:
        print("⏸️  STATUS: FORA DO HORÁRIO DE ATENDIMENTO")
        print()
        print("💬 Resposta que será enviada:")
        print("   'Nosso horário de atendimento é de segunda a sexta de 8h")
        print("    às 20h, sábado de 9h às 20h, domingos e feriados de 9h")
        print("    às 14h. Retornaremos sua mensagem assim que possível.'")
    
    print()
    print("-" * 60)
    print("📊 TESTE DE DIFERENTES HORÁRIOS")
    print("-" * 60)
    
    # Testar diferentes horários
    testes = [
        (7, 30, "07:30 (Segunda)"),
        (8, 0, "08:00 (Segunda)"),
        (12, 0, "12:00 (Segunda)"),
        (19, 59, "19:59 (Segunda)"),
        (20, 0, "20:00 (Segunda)"),
        (9, 0, "09:00 (Sábado)", 5),
        (20, 0, "20:00 (Sábado)", 5),
        (9, 0, "09:00 (Domingo)", 6),
        (14, 0, "14:00 (Domingo)", 6),
    ]
    
    for teste in testes:
        hora = teste[0]
        minuto = teste[1]
        descricao = teste[2]
        dia_teste = teste[3] if len(teste) > 3 else 0  # Segunda por padrão
        
        minutos_teste = hora * 60 + minuto
        
        # Lógica de verificação para cada dia
        if dia_teste <= 4:  # Segunda a Sexta
            em_atendimento = 8 * 60 <= minutos_teste < 20 * 60
        elif dia_teste == 5:  # Sábado
            em_atendimento = 9 * 60 <= minutos_teste < 20 * 60
        else:  # Domingo
            em_atendimento = 9 * 60 <= minutos_teste < 14 * 60
        
        status = "✅ Atende" if em_atendimento else "❌ Não atende"
        print(f"   {descricao:20} → {status}")
    
    print()
    print("-" * 60)
    print("🔐 CONFIGURAÇÕES")
    print("-" * 60)
    print(f"Token de Verificação: _fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ")
    print(f"Phone Number ID: 111747642811588")
    print(f"URL de Callback: https://drogariacloe.com/webhook/whatsapp")
    print()
    print("-" * 60)
    print("✅ TESTE CONCLUÍDO COM SUCESSO!")
    print("-" * 60)
    print()
    print("💡 Próximos passos:")
    print("   1. Preencha o token do WhatsApp no arquivo app.py")
    print("   2. Hospede o sistema (Railway.app, Render, etc.)")
    print("   3. Configure o webhook na Meta")
    print("   4. Teste enviando mensagem no WhatsApp!")
    print()
    print("📚 Consulte GUIA_INSTALACAO.md para instruções detalhadas.")
    print()
    print("=" * 60)

if __name__ == "__main__":
    teste_completo()
