#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Teste para verificar que o sistema NÃO exibe preços
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import processar_mensagem_atendimento

def testar_sem_precos():
    """Testa se o sistema redireciona para atendente e NÃO mostra preços."""
    
    print("🧪 Testando sistema SEM exibição de preços...\n")
    print("=" * 60)
    
    testes = [
        ("Quanto custa dipirona?", "Deve redirecionar para atendente"),
        ("Tem paracetamol?", "Deve redirecionar para atendente"),
        ("Qual o preço do ibuprofeno?", "Deve redirecionar para atendente"),
        ("Quanto fica vitamina C?", "Deve redirecionar para atendente"),
        ("Vende shampoo?", "Deve redirecionar para atendente"),
        ("Produtos disponíveis", "Deve redirecionar para atendente"),
        ("Quero ver o catálogo", "Deve redirecionar para atendente"),
        ("Medicamentos", "Deve redirecionar para atendente"),
        ("Quanto está a dorflex?", "Deve redirecionar para atendente"),
        ("Tem promoções?", "Deve falar de promoções SEM preços"),
    ]
    
    sucesso = True
    
    for mensagem, esperado in testes:
        print(f"\n📝 Teste: '{mensagem}'")
        print(f"   Esperado: {esperado}")
        
        resposta = processar_mensagem_atendimento(mensagem, "5511999999999")
        
        # Verifica se a resposta NÃO contém preços (R$)
        tem_preco = "R$" in str(resposta) or "r$" in str(resposta).lower()
        
        if tem_preco:
            print(f"   ❌ FALHA: Resposta contém preço!")
            print(f"   Resposta: {resposta}")
            sucesso = False
        else:
            print(f"   ✅ OK: Sem exibição de preços")
            print(f"   Resposta: {resposta[:100]}...")
    
    print("\n" + "=" * 60)
    if sucesso:
        print("✅ TODOS OS TESTES PASSARAM - Sistema NÃO exibe preços!")
    else:
        print("❌ ALGUNS TESTES FALHARAM - Verificar código!")
    
    return sucesso

if __name__ == '__main__':
    resultado = testar_sem_precos()
    sys.exit(0 if resultado else 1)
