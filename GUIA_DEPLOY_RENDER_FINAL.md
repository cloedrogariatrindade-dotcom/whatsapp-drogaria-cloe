# 🚀 Guia Completo: Deploy no Render.com - Drogaria Cloé

**Status:** ✅ Pronto para Deploy  
**Data:** 27 de Abril de 2026  
**Última Atualização:** Sistema completo testado localmente

---

## 📌 Resumo Executivo

Você tem um **sistema WhatsApp Business automatizado** e pronto para colocar em produção no Render.com (hospedagem gratuita).

**Arquivos Principais:**
- `app.py` - Servidor Flask com webhook
- `catalogo_produtos.json` - Catálogo de produtos
- `requirements.txt` - Dependências Python
- `.env` (você criará) - Variáveis de ambiente

---

## ⚡ Pré-Requisitos

- ✅ Conta GitHub (crie em https://github.com se não tiver)
- ✅ Conta Render.com (crie em https://render.com se não tiver)
- ✅ Credenciais do Meta (já temos!)

---

## 🎯 PASSO 1: Preparar o Repositório GitHub

### **1.1 Criar Repositório no GitHub**

1. **Acesse:** https://github.com/new
2. **Nome:** `whatsapp-drogaria-cloe`
3. **Descrição:** "Sistema de automação WhatsApp para Drogaria Cloé"
4. **Visibilidade:** Public (necessário para Render.com)
5. **Clique:** "Create repository"

### **1.2 Preparar os Arquivos Localmente**

Você já tem os arquivos em `/home/ubuntu/whatsapp_webhook/`. Vamos configurar o Git:

```bash
cd /home/ubuntu/whatsapp_webhook
git init
git add .
git commit -m "Initial commit - Sistema WhatsApp Drogaria Cloé"
```

### **1.3 Conectar ao GitHub**

```bash
git remote add origin https://github.com/SEU_USERNAME/whatsapp-drogaria-cloe.git
git branch -M main
git push -u origin main
```

**Substitua `SEU_USERNAME` pelo seu username do GitHub!**

---

## 🎯 PASSO 2: Configurar no Render.com

### **2.1 Criar Novo Web Service**

1. **Acesse:** https://dashboard.render.com
2. **Clique:** "New +" → "Web Service"
3. **Selecione:** "Public Git repository"
4. **Cole a URL:** `https://github.com/SEU_USERNAME/whatsapp-drogaria-cloe.git`
5. **Clique:** "Connect"

### **2.2 Preencher Configurações**

| Campo | Valor |
|-------|-------|
| **Name** | `whatsapp-drogaria-cloe` |
| **Runtime** | Python 3 |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `gunicorn app:app` |
| **Region** | São Paulo (srvp) |
| **Plan** | Free |

### **2.3 Adicionar Environment Variables**

**Clique em "Add Environment Variable"** e adicione:

```
WHATSAPP_TOKEN = EAAQ41xdHHfkBRVUga4AIlgnZBkLEIUn6Nq9TkInKwAVvGSMUsrPzvDa6KvZA2Ga5afUs4DH8kTYQe5QMhWZC9UDHjSwRijaGwoqJ7xWXTKPTtRIpcZCqo0jkSpgTAPQ1I5fUH1OfGtgsovUKLa1DLCSi1GD4FEq7ZCymHZBZBBZBAL0BxSnFZAPj7HGGvZAFMzXMgTZARZAlcbbYnEsGLLl2psnZCHbrZBRE15BZC9gnFrJR7IJEfRfwVU1oi3vZAxDduDP2mYQyXYZCBJJgPIEnQOSmw4kW3aZAUz2hFUc0MC

PHONE_NUMBER_ID = 1117476428115889

VERIFY_TOKEN = _fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ
```

### **2.4 Deploy**

1. **Clique:** "Create Web Service"
2. **Aguarde:** 3-5 minutos
3. **Quando pronto:** Aparecerá uma URL como:
   ```
   https://whatsapp-drogaria-cloe.onrender.com
   ```
4. **Copie essa URL!** Você usará no Meta.

---

## 🎯 PASSO 3: Configurar Webhook no Meta

Quando o Render terminar o deploy:

### **3.1 Voltar ao Meta for Developers**

1. **Acesse:** https://developers.facebook.com/apps/1188396366503417/whatsapp-business/wa-dev-console/
2. **Menu lateral:** WhatsApp → Configuração
3. **Procure:** "Webhooks"

### **3.2 Adicionar Webhook**

1. **Clique:** "Configurar Webhook"
2. **Callback URL:** Cole a URL do Render:
   ```
   https://whatsapp-drogaria-cloe.onrender.com/webhook
   ```
3. **Verify Token:**
   ```
   _fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ
   ```
4. **Clique:** "Verificar e salvar"

### **3.3 Inscrever em Webhooks**

1. **Procure:** "Webhook fields" ou "Eventos"
2. **Selecione:**
   - ✅ `messages`
   - ✅ `message_status`
3. **Salve**

---

## ✅ Verificação Final

### **Teste 1: Webhook Conectado**

Deve aparecer "✅ Conectado" ou "Active" na tela de webhooks.

### **Teste 2: Enviar Mensagem**

Envie uma mensagem WhatsApp para o número registrado. A resposta deve aparecer em segundos.

### **Teste 3: Verificar Logs**

No Render.com:
1. **Vá para:** Dashboard → Seu serviço
2. **Abra:** Logs
3. Deve mostrar requisições de entrada

---

## 🔄 Atualizações Futuras

Quando precisar fazer mudanças:

```bash
cd /home/ubuntu/whatsapp_webhook
# Faça as alterações nos arquivos
git add .
git commit -m "Descrição das alterações"
git push origin main
```

O Render.com **automaticamente fará redeploy!**

---

## 🚨 Solução de Problemas

### **Erro: "Invalid webhook"**
- Verifique o `VERIFY_TOKEN`
- Certifique-se a URL é acessível (teste em browser)

### **Não recebe mensagens**
- Confirme token no Meta é o mesmo da variável de ambiente
- Verifique PHONE_NUMBER_ID

### **Aplicação cai após 30 seg**
- Verifique `requirements.txt` tem `gunicorn`
- Procure por imports faltando em `app.py`

---

## 📞 Próximas Etapas

1. **Upload para GitHub**
2. **Deploy no Render.com**
3. **Configurar Webhook no Meta**
4. **Testar com mensagens reais**
5. **Registrar número real da Drogaria**

---

**Você está 100% pronto! 🎉**
