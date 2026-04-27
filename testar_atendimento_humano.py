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
ARQUIVO_PEDIDOS_FORA_HORARIO_TESTE = "/tmp/pedidos_fora_horario_teste.json"


def colorir(texto, cor):
    return f"{cor}{texto}{RESET}"


def carregar_json_lista(caminho):
    if not os.path.exists(caminho):
        return []

    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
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


def executar_fluxo_real(numero_cliente, mensagem, nome_cliente="Cliente Teste"):
    """Reproduz a prioridade usada em webhook_receive(), usando funções reais do app.py."""
    if not app_module.esta_em_horario_atendimento():
        return app_module.processar_fluxo_fora_horario(numero_cliente, mensagem, nome_cliente=nome_cliente)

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


def assert_condicao(condicao, mensagem_sucesso, mensagem_erro):
    if condicao:
        print(colorir(f"✅ {mensagem_sucesso}", VERDE))
        return True

    print(colorir(f"❌ {mensagem_erro}", VERMELHO))
    return False


def testar_mensagem_fora_horario_dinamica(tz):
    print(colorir("\n🧪 Testando mensagem dinâmica fora do horário", AMARELO))

    casos = [
        {
            "titulo": "Noite (20h+)",
            "data_hora": tz.localize(datetime(2026, 4, 27, 22, 0)),
            "frase_esperada": "pra amanhã",
            "hora_esperada": "22h",
        },
        {
            "titulo": "Madrugada (0h-8h)",
            "data_hora": tz.localize(datetime(2026, 4, 28, 2, 30)),
            "frase_esperada": "assim que abrirmos",
            "hora_esperada": "2h30",
        },
        {
            "titulo": "Domingo após 14h",
            "data_hora": tz.localize(datetime(2026, 5, 3, 15, 10)),
            "frase_esperada": "na segunda-feira",
            "hora_esperada": "15h10",
        },
    ]

    todos_ok = True

    for caso in casos:
        datetime_fake = criar_datetime_fake(caso["data_hora"])
        with patch.object(app_module, "datetime", datetime_fake):
            mensagem = app_module.obter_mensagem_fora_horario(nome_cliente="Maria")

        print(colorir(f"\n- {caso['titulo']}", AZUL))
        ok_frase = assert_condicao(
            caso["frase_esperada"] in mensagem,
            f"Frase adaptativa correta: '{caso['frase_esperada']}'",
            f"Frase adaptativa ausente. Esperado conter: '{caso['frase_esperada']}'",
        )
        ok_hora = assert_condicao(
            caso["hora_esperada"] in mensagem,
            f"Hora dinâmica correta: '{caso['hora_esperada']}'",
            f"Hora dinâmica ausente. Esperado conter: '{caso['hora_esperada']}'",
        )
        ok_nome = assert_condicao(
            "Olá, Maria! 👋" in mensagem,
            "Saudação com nome correta",
            "Saudação com nome não encontrada",
        )

        todos_ok = todos_ok and ok_frase and ok_hora and ok_nome

    return todos_ok


def testar_fluxo_salvar_pedido_fora_horario(tz):
    print(colorir("\n🧪 Testando fluxo de aviso + salvamento de pedido fora do horário", AMARELO))

    numero_teste = "5511999999999"

    if os.path.exists(app_module.PEDIDOS_FORA_HORARIO_FILE):
        os.remove(app_module.PEDIDOS_FORA_HORARIO_FILE)

    # 1ª mensagem: deve enviar aviso fora do horário
    dt_primeira = criar_datetime_fake(tz.localize(datetime(2026, 4, 27, 22, 0)))
    with patch.object(app_module, "datetime", dt_primeira):
        resposta_1 = executar_fluxo_real(numero_teste, "Oi", nome_cliente="Maria")

    # 2ª mensagem: deve salvar pedido e confirmar
    dt_segunda = criar_datetime_fake(tz.localize(datetime(2026, 4, 27, 22, 2)))
    with patch.object(app_module, "datetime", dt_segunda):
        resposta_2 = executar_fluxo_real(numero_teste, "Quero 1 dipirona e 1 vitamina C", nome_cliente="Maria")

    pedidos = carregar_json_lista(app_module.PEDIDOS_FORA_HORARIO_FILE)
    pedidos_cliente = [p for p in pedidos if p.get("numero") == numero_teste]
    ultimo_pedido = pedidos_cliente[-1] if pedidos_cliente else {}

    ok_1 = assert_condicao(
        "Sou a Cloé da Drogaria Cloé!" in resposta_1,
        "Primeira resposta enviou aviso fora do horário",
        "Primeira resposta não enviou o aviso esperado",
    )
    ok_2 = assert_condicao(
        resposta_2.strip() == "Anotado! Vamos te retornar assim que possível! 💚",
        "Segunda resposta confirmou anotação",
        "Segunda resposta não confirmou anotação corretamente",
    )
    ok_3 = assert_condicao(
        ultimo_pedido.get("tipo") == "pedido_fora_horario" and "dipirona" in (ultimo_pedido.get("mensagem") or ""),
        "Pedido foi salvo no arquivo com tipo correto",
        "Pedido não foi salvo corretamente no arquivo",
    )

    return ok_1 and ok_2 and ok_3


def main():
    # Usar arquivos separados para não misturar com dados reais
    app_module.SOLICITACOES_FILE = ARQUIVO_SOLICITACOES_TESTE
    app_module.PEDIDOS_FORA_HORARIO_FILE = ARQUIVO_PEDIDOS_FORA_HORARIO_TESTE

    for caminho in [ARQUIVO_SOLICITACOES_TESTE, ARQUIVO_PEDIDOS_FORA_HORARIO_TESTE]:
        if os.path.exists(caminho):
            os.remove(caminho)

    tz = app_module.TIMEZONE
    numero_teste = "5511999999999"

    cenarios = [
        {
            "titulo": "Fora do horário + pedido de atendente (1ª msg envia aviso)",
            "data_hora": tz.localize(datetime(2026, 4, 27, 22, 0)),
            "mensagem": "Quero falar com atendente agora"
        },
        {
            "titulo": "Fora do horário + mensagem normal (2ª msg salva pedido)",
            "data_hora": tz.localize(datetime(2026, 4, 27, 22, 5)),
            "mensagem": "Oi, vocês têm dipirona?"
        },
        {
            "titulo": "Dentro do horário + pedido de atendente",
            "data_hora": tz.localize(datetime(2026, 4, 27, 10, 0)),
            "mensagem": "3"
        },
        {
            "titulo": "Dentro do horário + mensagem normal",
            "data_hora": tz.localize(datetime(2026, 4, 27, 10, 5)),
            "mensagem": "Olá, quero fazer um pedido"
        }
    ]

    print(colorir("\n🧪 Teste da lógica de atendimento humano (real do app.py)", AMARELO))

    for cenario in cenarios:
        datetime_fake = criar_datetime_fake(cenario["data_hora"])

        with patch.object(app_module, "datetime", datetime_fake):
            total_antes = len(carregar_json_lista(app_module.SOLICITACOES_FILE))
            pedidos_antes = len(carregar_json_lista(app_module.PEDIDOS_FORA_HORARIO_FILE))
            resposta = executar_fluxo_real(numero_teste, cenario["mensagem"])
            total_depois = len(carregar_json_lista(app_module.SOLICITACOES_FILE))
            pedidos_depois = len(carregar_json_lista(app_module.PEDIDOS_FORA_HORARIO_FILE))

            salvou = (total_depois > total_antes) or (pedidos_depois > pedidos_antes)

            imprimir_cenario(
                titulo=cenario["titulo"],
                data_hora_simulada=cenario["data_hora"],
                mensagem=cenario["mensagem"],
                resposta=resposta,
                salvou=salvou,
            )

    ok_msg_dinamica = testar_mensagem_fora_horario_dinamica(tz)
    ok_fluxo_fora = testar_fluxo_salvar_pedido_fora_horario(tz)

    print(colorir("\n✅ Teste finalizado.", VERDE if (ok_msg_dinamica and ok_fluxo_fora) else VERMELHO))
    print(f"Arquivo de solicitações usado no teste: {ARQUIVO_SOLICITACOES_TESTE}")
    print(f"Arquivo de pedidos fora do horário usado no teste: {ARQUIVO_PEDIDOS_FORA_HORARIO_TESTE}")


if __name__ == "__main__":
    main()
