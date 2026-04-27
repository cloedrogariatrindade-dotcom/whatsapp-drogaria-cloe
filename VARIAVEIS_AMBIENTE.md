# 🔐 Variáveis de Ambiente - Guia Completo

Este documento explica todas as variáveis de ambiente necessárias para o funcionamento do sistema WhatsApp Webhook.

---

## 📋 Índice

1. [O que são Variáveis de Ambiente?](#o-que-são-variáveis-de-ambiente)
2. [Variáveis Obrigatórias](#variáveis-obrigatórias)
3. [Variáveis Opcionais](#variáveis-opcionais)
4. [Como Configurar no Render](#como-configurar-no-render)
5. [Como Configurar Localmente](#como-configurar-localmente)
6. [Segurança](#segurança)
7. [Troubleshooting](#troubleshooting)

---

## O que são Variáveis de Ambiente?

Variáveis de ambiente são configurações que ficam **fora do código** e permitem que você:

- ✅ Guarde informações sensíveis (tokens, senhas) com segurança
- ✅ Configure o sistema sem alterar código
- ✅ Use valores diferentes em desenvolvimento e produção
- ✅ Mantenha credenciais privadas

**Nunca coloque tokens ou senhas diretamente no código!** Use sempre variáveis de ambiente.

---

## Variáveis Obrigatórias

### 1. `WHATSAPP_TOKEN`

**O que é:** Token de acesso para usar a API do WhatsApp Business.

**Onde conseguir:**
1. Acesse [Meta for Developers](https://developers.facebook.com/)
2. Entre no seu app WhatsApp
3. Menu lateral: **WhatsApp** → **API Setup**
4. Procure por "**Temporary access token**" ou "**Token de acesso**"
5. Copie o token (começa com `EAA...`)

**Tipos de token:**

| Tipo | Duração | Recomendado para |
|------|---------|------------------|
| **Temporary** | 24 horas | Testes rápidos |
| **Long-lived** | 60 dias | Desenvolvimento |
| **Permanent** | Nunca expira* | Produção |

*Pode ser revogado manualmente

**Como gerar token permanente:**
1. No Meta for Developers, vá para **Business Settings**
2. Navegue para **System Users**
3. Crie um novo System User
4. Atribua o app WhatsApp a esse usuário
5. Gere um token de acesso permanente
6. Salve esse token (só será mostrado uma vez!)

**Formato do token:**
```
EAAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Exemplo de configuração:**
```bash
WHATSAPP_TOKEN=EAABxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**⚠️ IMPORTANTE:**
- Nunca compartilhe este token
- Não comite no Git
- Regenere se suspeitar de vazamento
- Use token permanente em produção

---

### 2. `PHONE_NUMBER_ID`

**O que é:** Identificador único do número de telefone WhatsApp Business vinculado ao seu app.

**Onde conseguir:**
1. Acesse [Meta for Developers](https://developers.facebook.com/)
2. Entre no seu app WhatsApp
3. Menu lateral: **WhatsApp** → **API Setup**
4. Procure por "**Phone Number ID**"
5. Copie o número (15 dígitos)

**Não confunda com:**
- ❌ Número de telefone real (ex: +55 11 9 1234-5678)
- ❌ WhatsApp Business Account ID
- ✅ Phone Number ID (número longo de 15 dígitos)

**Formato:**
```
123456789012345
```

**Exemplo de configuração:**
```bash
PHONE_NUMBER_ID=123456789012345
```

**Como verificar se está correto:**
Faça uma requisição de teste:
```bash
curl https://graph.facebook.com/v18.0/123456789012345 \
  -H "Authorization: Bearer SEU_WHATSAPP_TOKEN"
```

Se retornar dados do número, está correto!

---

### 3. `VERIFY_TOKEN`

**O que é:** Uma senha que você mesmo cria para validar o webhook.

**Como funciona:**
1. Você inventa uma senha (ex: `drogariacloe2024`)
2. Configura no Render como variável de ambiente
3. Usa a mesma senha no Meta for Developers ao configurar webhook
4. O Meta envia essa senha para seu sistema verificar se é você mesmo

**Requisitos:**
- ✅ Pode ser qualquer texto
- ✅ Recomendado: use letras, números e caracteres especiais
- ✅ Tamanho mínimo: 8 caracteres
- ❌ Não use espaços

**Exemplos de tokens válidos:**
```
drogariacloe2024
webhook_verify_token_123
meu-token-seguro-2024
Cloe@Webhook#2024
```

**Exemplo de configuração:**
```bash
VERIFY_TOKEN=drogariacloe2024
```

**⚠️ IMPORTANTE:**
- Anote este valor! Você vai precisar ao configurar o webhook no Meta
- Use o **exato mesmo valor** nos dois lugares
- Diferenciação de maiúsculas/minúsculas importa

---

## Variáveis Opcionais

### 4. `PORT` (Opcional)

**O que é:** Porta em que o servidor web vai rodar.

**Valor padrão:** `10000` (Render usa esta porta automaticamente)

**Quando configurar:** Geralmente não é necessário no Render. Útil apenas se rodar localmente em porta diferente.

**Exemplo:**
```bash
PORT=5000  # Para desenvolvimento local
```

---

### 5. `PYTHON_VERSION` (Opcional)

**O que é:** Versão do Python a ser usada.

**Valor recomendado:** `3.11.0`

**Exemplo:**
```bash
PYTHON_VERSION=3.11.0
```

**Quando configurar:** O `render.yaml` já define isso. Configure manualmente apenas se não usar Blueprint.

---

### 6. `DEBUG` (Opcional - Desenvolvimento)

**O que é:** Ativa modo debug para ver logs detalhados.

**Valores:**
- `True` ou `1` = Ativado
- `False` ou `0` = Desativado

**Exemplo:**
```bash
DEBUG=False  # Produção
DEBUG=True   # Desenvolvimento
```

**⚠️ NUNCA ative DEBUG em produção!**

---

### 7. `ADMIN_USER` e `ADMIN_PASSWORD` (Opcional)

**O que é:** Credenciais para proteger o painel administrativo.

**Se você implementar autenticação no painel:**
```bash
ADMIN_USER=admin
ADMIN_PASSWORD=senha_super_segura_123
```

**Dica:** Use geradores de senha para criar senhas fortes.

---

## Como Configurar no Render

### Método 1: Via Dashboard (Recomendado)

1. **Acesse o Dashboard do Render:**
   - Vá para [dashboard.render.com](https://dashboard.render.com)
   - Faça login

2. **Selecione seu serviço:**
   - Clique no nome do serviço (ex: `whatsapp-webhook`)

3. **Vá para Environment:**
   - Menu lateral esquerdo → **Environment**

4. **Adicione cada variável:**
   - Clique em **"Add Environment Variable"**
   - Preencha:
     - **Key:** Nome da variável (ex: `WHATSAPP_TOKEN`)
     - **Value:** Valor da variável
   - Clique em **"Add"**

5. **Repita para todas as variáveis obrigatórias:**
   - `WHATSAPP_TOKEN`
   - `PHONE_NUMBER_ID`
   - `VERIFY_TOKEN`

6. **Salve e aguarde:**
   - O serviço reiniciará automaticamente
   - Aguarde 1-2 minutos

### Método 2: Via render.yaml

Você pode definir variáveis no arquivo `render.yaml`:

```yaml
envVars:
  - key: WHATSAPP_TOKEN
    sync: false  # Configurar manualmente no Dashboard
  - key: PHONE_NUMBER_ID
    sync: false
  - key: VERIFY_TOKEN
    sync: false
  - key: PYTHON_VERSION
    value: 3.11.0  # Valor fixo
```

**Nota:** Valores sensíveis (tokens, senhas) devem ser configurados manualmente no Dashboard com `sync: false`.

---

## Como Configurar Localmente

### Opção 1: Arquivo `.env` (Recomendado)

1. **Crie arquivo `.env` na raiz do projeto:**
```bash
WHATSAPP_TOKEN=EAABxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
PHONE_NUMBER_ID=123456789012345
VERIFY_TOKEN=drogariacloe2024
DEBUG=True
PORT=5000
```

2. **Adicione `.env` ao `.gitignore`:**
```bash
echo ".env" >> .gitignore
```

3. **Use biblioteca `python-dotenv`:**
```python
from dotenv import load_dotenv
import os

load_dotenv()

WHATSAPP_TOKEN = os.getenv('WHATSAPP_TOKEN')
PHONE_NUMBER_ID = os.getenv('PHONE_NUMBER_ID')
```

### Opção 2: Exportar no terminal

```bash
export WHATSAPP_TOKEN="EAABxxxxxx..."
export PHONE_NUMBER_ID="123456789012345"
export VERIFY_TOKEN="drogariacloe2024"

# Rodar aplicação
python app.py
```

**Nota:** Variáveis exportadas assim são perdidas ao fechar o terminal.

### Opção 3: Arquivo `.bashrc` ou `.zshrc`

Adicione ao final do arquivo `~/.bashrc` (ou `~/.zshrc`):

```bash
export WHATSAPP_TOKEN="EAABxxxxxx..."
export PHONE_NUMBER_ID="123456789012345"
export VERIFY_TOKEN="drogariacloe2024"
```

Depois:
```bash
source ~/.bashrc
```

---

## Segurança

### ✅ Boas Práticas

1. **Nunca comite credenciais:**
   ```bash
   # Adicione ao .gitignore:
   .env
   .env.local
   .env.production
   *.pem
   *.key
   ```

2. **Use diferentes valores em dev/prod:**
   - Desenvolvimento: Tokens de teste
   - Produção: Tokens permanentes

3. **Rotacione tokens regularmente:**
   - Gere novos tokens a cada 3-6 meses
   - Especialmente se houver suspeita de vazamento

4. **Use serviços de gerenciamento de segredos (avançado):**
   - AWS Secrets Manager
   - HashiCorp Vault
   - Render Secret Files

5. **Restrinja acesso:**
   - Apenas pessoas autorizadas devem ter acesso
   - Use controle de permissões

### ❌ Erros Comuns de Segurança

1. ❌ Comitar `.env` no Git
2. ❌ Deixar tokens hardcoded no código
3. ❌ Compartilhar tokens por email/chat
4. ❌ Usar mesmo token em todos ambientes
5. ❌ Não revogar tokens quando sair de projeto

---

## Troubleshooting

### Problema: "Variable not found" ou valor vazio

**Causa:** Variável não foi configurada.

**Solução:**
1. Verifique se a variável existe no Render: Dashboard → Environment
2. Certifique-se que não há espaços antes/depois do nome
3. Aguarde o serviço reiniciar após adicionar variável

### Problema: "Invalid token"

**Causa:** Token expirou ou está incorreto.

**Solução:**
1. Gere novo token no Meta for Developers
2. Copie o token completo (sem espaços)
3. Atualize a variável `WHATSAPP_TOKEN` no Render
4. Aguarde reinicialização

### Problema: Webhook verification failed

**Causa:** `VERIFY_TOKEN` diferente entre Render e Meta.

**Solução:**
1. Veja qual valor está no Render (Dashboard → Environment)
2. Use **exato mesmo valor** no Meta for Developers
3. Verifique maiúsculas/minúsculas
4. Tente novamente a verificação

### Problema: Variável funciona local mas não no Render

**Causa:** Esqueceu de configurar no Render.

**Solução:**
1. Variáveis do `.env` local não são enviadas ao Render
2. Configure manualmente cada variável no Dashboard do Render
3. Verifique se não há typo nos nomes

---

## Exemplo Completo

### Arquivo `.env` (Local - Desenvolvimento)
```bash
# WhatsApp API
WHATSAPP_TOKEN=EAABxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
PHONE_NUMBER_ID=123456789012345
VERIFY_TOKEN=drogariacloe2024

# Server
PORT=5000
DEBUG=True

# Admin (se implementado)
ADMIN_USER=admin
ADMIN_PASSWORD=senha_local_123
```

### Configuração no Render (Produção)
```
WHATSAPP_TOKEN=EAAByyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy
PHONE_NUMBER_ID=987654321098765
VERIFY_TOKEN=drogariacloe2024
PYTHON_VERSION=3.11.0
PORT=10000
DEBUG=False
```

---

## Validação

Para validar que todas as variáveis estão configuradas corretamente, você pode criar um script de verificação:

```python
import os
import sys

required_vars = [
    'WHATSAPP_TOKEN',
    'PHONE_NUMBER_ID',
    'VERIFY_TOKEN'
]

missing = []
for var in required_vars:
    if not os.getenv(var):
        missing.append(var)

if missing:
    print("❌ Variáveis faltando:")
    for var in missing:
        print(f"  - {var}")
    sys.exit(1)
else:
    print("✅ Todas as variáveis obrigatórias estão configuradas!")

# Validar formato
token = os.getenv('WHATSAPP_TOKEN')
if not token.startswith('EAA'):
    print("⚠️ WHATSAPP_TOKEN pode estar incorreto (deve começar com EAA)")

phone_id = os.getenv('PHONE_NUMBER_ID')
if not phone_id.isdigit() or len(phone_id) != 15:
    print("⚠️ PHONE_NUMBER_ID pode estar incorreto (deve ter 15 dígitos)")

print("\n✅ Configuração validada com sucesso!")
```

---

## Referências

- [Documentação do Render sobre Environment Variables](https://render.com/docs/environment-variables)
- [Meta for Developers - WhatsApp Business API](https://developers.facebook.com/docs/whatsapp/business-management-api/get-started)
- [Guia de Segredos do GitHub](https://docs.github.com/en/actions/security-guides/encrypted-secrets)

---

**Última atualização:** 2024
**Versão:** 1.0
