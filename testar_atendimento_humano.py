#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Script de teste da lógica de atendimento humano por horário."""

import json
import os
from datetime import datetime
from unittest.mock import patch

import app as app_module

# Cores ANSI
RESET = "\033[0m"
VERDE = "\033[92m"
VERMELHO = "\033[91m"
AZUL = "\033[94m"
AMARELO = "\033[93m"

ARQUIVO_SOLICITACOES_TESTE = "/tmp/solicitacoes_atendimento_teste.json"


def colorir(texto, cor):
    return f"{cor}{texto}{RESET}"


def carregar_solicitacoes():
    if not os.path.exists(app_module.SOLICITACOES_FILE):
        return []

    try:
        with open(app_module.SOLICITACOES_FILE, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
            return dados if isinstance(dados, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def criar_datetime_fake(data_hora_simulada):
    class DateTimeFake:
        @classmethod
        def now(cls, tz=None):
            if tz is not None:
                return data_hora_simulada.astimezone(tz)
            return data_hora_simulada

    return DateTimeFake


def executar_fluxo_real(numero_cliente, mensagem):
    """Reproduz a mesma prioridade usada em webhook_receive(), usando funções reais do app.py."""
    if not app_module.esta_em_horario_atendimento():
        return app_module.obter_mensagem_fora_horario()

    if app_module.detectar_solicitacao_humano(mensagem):
        return app_module.processar_solicitacao_atendimento_humano(numero_cliente, mensagem)

    return app_module.processar_mensagem_atendimento(mensagem, numero_cliente)


def imprimir_cenario(titulo, data_hora_simulada, mensagem, resposta, salvou):
    status_salvou = colorir("SIM", VERDE) if salvou else colorir("NÃO", VERMELHO)

    print(colorir("\n" + "=" * 80, AZUL))
    print(colorir(f"Cenário: {titulo}", AZUL))
    print(colorir("=" * 80, AZUL))
    print(f"Horário simulado : {data_hora_simulada.strftime('%Y-%m-%d %H:%M (%A)')}")
    print(f"Mensagem cliente : {mensagem}")
    print(f"Resposta do bot  : {resposta}")
    print(f"Salvou solicitação? {status_salvou}")


def main():
    # Usar arquivo separado para não misturar com dados reais
    app_module.SOLICITACOES_FILE = ARQUIVO_SOLICITACOES_TESTE

    if os.path.exists(ARQUIVO_SOLICITACOES_TESTE):
        os.remove(ARQUIVO_SOLICITACOES_TESTE)

    tz = app_module.TIMEZONE
    numero_teste = "5511999999999"

    cenarios = [
        {
            "titulo": "Fora do horário + pedido de atendente",
            "data_hora": tz.localize(datetime(2026, 4, 27, 22, 0)),  # segunda-feira
            "mensagem": "Quero falar com atendente agora"
        },
        {
            "titulo": "Fora do horário + mensagem normal",
            "data_hora": tz.localize(datetime(2026, 4, 27, 22, 5)),  # segunda-feira
            "mensagem": "Oi, vocês têm dipirona?"
        },
        {
            "titulo": "Dentro do horário + pedido de atendente",
            "data_hora": tz.localize(datetime(2026, 4, 27, 10, 0)),  # segunda-feira
            "mensagem": "3"
        },
        {
            "titulo": "Dentro do horário + mensagem normal",
            "data_hora": tz.localize(datetime(2026, 4, 27, 10, 5)),  # segunda-feira
            "mensagem": "Olá, quero fazer um pedido"
        }
    ]

    print(colorir("\n🧪 Teste da lógica de atendimento humano (real do app.py)", AMARELO))

    for cenario in cenarios:
        datetime_fake = criar_datetime_fake(cenario["data_hora"])

        with patch.object(app_module, "datetime", datetime_fake):
            total_antes = len(carregar_solicitacoes())
            resposta = executar_fluxo_real(numero_teste, cenario["mensagem"])
            total_depois = len(carregar_solicitacoes())
            salvou = total_depois > total_antes

            imprimir_cenario(
                titulo=cenario["titulo"],
                data_hora_simulada=cenario["data_hora"],
                mensagem=cenario["mensagem"],
                resposta=resposta,
                salvou=salvou,
            )

    print(colorir("\n✅ Teste finalizado.", VERDE))
    print(f"Arquivo de solicitações usado no teste: {ARQUIVO_SOLICITACOES_TESTE}")


if __name__ == "__main__":
    main()
