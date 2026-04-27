# 🚀 Guia Completo - WhatsApp Business Automation
## Drogaria Cloe - Sistema de Atendimento Automático

---

## 📋 O Que Este Sistema Faz?

✅ Recebe mensagens do WhatsApp Business automaticamente  
✅ Verifica o horário atual (Brasil - São Paulo)  
✅ **FORA DO HORÁRIO**: Responde com mensagem automática informando o horário de atendimento  
✅ **DENTRO DO HORÁRIO**: Responde com chatbot inteligente ou encaminha para atendente  
✅ Marca mensagens como lidas  
✅ Log completo de todas as conversas

---

## ⏰ Regras de Horário (Já Configuradas)

| Dia | Horário de Atendimento |
|-----|----------------------|
| Segunda a Sexta | 08:00 às 20:00 |
| Sábado | 09:00 às 20:00 |
| Domingo e Feriados | 09:00 às 14:00 |

**Fora destes horários**, o sistema responde automaticamente:
> "Nosso horário de atendimento é de segunda a sexta de 8h às 20h, sábado de 9h às 20h, domingos e feriados de 9h às 14h. Retornaremos sua mensagem assim que possível."

---

## 📦 Passo 1: Completar Configuração no Facebook

Você está nesta tela agora:

![Webhook Configuration](https://i.imgur.com/example.png)

### ✏️ Preencha os campos:

1. **URL de callback**: (já está preenchido)
   ```
   https://drogariacloe.com/webhook/whatsapp
   ```

2. **Verificar token**: (COPIE E COLE ESTE)
   ```
   _fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ
   ```

3. Clique em **"Verificar e Salvar"**

---

## 🔐 Passo 2: Copiar o Token de Acesso

Antes de sair desta página:

1. **Role para cima** na mesma tela
2. Procure por **"Token de acesso"** ou **"Access Token"**
3. Clique em **"Copiar"**
4. **GUARDE ESTE TOKEN** - você vai precisar dele no próximo passo

⚠️ **IMPORTANTE**: Este token é como uma senha. Não compartilhe com ninguém!

---

## 💻 Passo 3: Instalar o Sistema no Servidor

Agora você precisa **hospedar** este sistema para que ele fique rodando 24/7.

### Opção A: Usar Servidor Próprio (VPS)

Se você tem um servidor (VPS) com acesso SSH:

```bash
# 1. Conectar no servidor via SSH
ssh usuario@drogariacloe.com

# 2. Fazer upload dos arquivos
# (Use FileZilla, SCP ou git clone)

# 3. Instalar dependências
cd /caminho/para/whatsapp_webhook
pip3 install -r requirements.txt

# 4. Configurar variáveis (abrir arquivo)
nano app.py

# Localize a linha WHATSAPP_TOKEN e cole seu token:
WHATSAPP_TOKEN = "COLE_SEU_TOKEN_AQUI"

# Salvar: Ctrl+O, Enter, Ctrl+X

# 5. Iniciar o servidor
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### Opção B: Usar Serviços de Hospedagem Gratuitos

#### **Railway.app** (Recomendado - Grátis)

1. Acesse: https://railway.app
2. Faça login com GitHub
3. Clique em **"New Project"** → **"Deploy from GitHub repo"**
4. Faça upload dos arquivos deste projeto
5. Configure as variáveis de ambiente:
   - `WHATSAPP_TOKEN`: [seu token copiado]
   - `VERIFY_TOKEN`: `_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ`
   - `PHONE_NUMBER_ID`: `111747642811588`
6. Deploy automático!

#### **Render.com** (Alternativa Gratuita)

1. Acesse: https://render.com
2. Crie uma conta
3. **New** → **Web Service**
4. Conecte seu repositório GitHub
5. Configure:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn -w 4 -b 0.0.0.0:$PORT app:app`
6. Adicione as variáveis de ambiente (mesmas acima)

#### **Heroku** (Pago, mas tem trial)

```bash
# 1. Instalar Heroku CLI
# 2. Fazer login
heroku login

# 3. Criar app
heroku create drogariacloe-whatsapp

# 4. Configurar variáveis
heroku config:set WHATSAPP_TOKEN="seu_token_aqui"
heroku config:set VERIFY_TOKEN="_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ"
heroku config:set PHONE_NUMBER_ID="111747642811588"

# 5. Deploy
git push heroku main
```

---

## ⚙️ Passo 4: Configurar Nginx (Se usar VPS próprio)

Se você hospedou em um servidor próprio, precisa configurar o Nginx para redirecionar `drogariacloe.com/webhook/whatsapp` para o servidor Flask:

```nginx
# /etc/nginx/sites-available/drogariacloe.com

server {
    listen 80;
    server_name drogariacloe.com;

    location /webhook/whatsapp {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # Resto do seu site
    location / {
        # configuração existente
    }
}
```

```bash
# Recarregar Nginx
sudo systemctl reload nginx
```

---

## 🧪 Passo 5: Testar o Sistema

### Teste 1: Verificar se o servidor está rodando

Acesse no navegador:
```
https://drogariacloe.com/health
```

Deve retornar:
```json
{
  "status": "ok",
  "horario_atual": "2026-04-26 15:30:00",
  "em_atendimento": true,
  "timezone": "America/Sao_Paulo"
}
```

### Teste 2: Verificar horário de atendimento

Acesse:
```
https://drogariacloe.com/test-horario
```

Deve mostrar se está dentro ou fora do horário.

### Teste 3: Enviar mensagem de teste no WhatsApp

1. Abra o WhatsApp
2. Envie uma mensagem para o número da Drogaria Cloe
3. Você deve receber resposta automática

---

## 🎨 Passo 6: Personalizar Respostas (Opcional)

Edite o arquivo `app.py`, na função `processar_mensagem_atendimento()`:

```python
def processar_mensagem_atendimento(mensagem, numero_cliente):
    mensagem_lower = mensagem.lower().strip()
    
    # ADICIONE SUAS PRÓPRIAS RESPOSTAS AQUI
    if 'preço' in mensagem_lower or 'valor' in mensagem_lower:
        return "Para consultar preços, me envie o nome do medicamento."
    
    elif 'delivery' in mensagem_lower or 'entrega' in mensagem_lower:
        return "Fazemos entregas em até 30 minutos! Informe seu endereço."
    
    # ... adicione mais condições
```

---

## 📊 Logs e Monitoramento

O sistema gera logs automáticos. Para visualizar:

```bash
# Se estiver rodando com Gunicorn
tail -f gunicorn.log

# Ou veja os logs do Railway/Render no painel deles
```

---

## 🔄 Atualizar o Sistema

Quando quiser alterar as respostas ou regras:

1. Edite o arquivo `app.py`
2. Salve as alterações
3. Reinicie o servidor:

```bash
# VPS
sudo systemctl restart whatsapp-webhook

# Railway/Render
# Faça commit no GitHub - deploy automático
```

---

## ❓ Problemas Comuns

### "Webhook verification failed"
- ✅ Verifique se o token está correto
- ✅ Certifique-se de que o servidor está rodando
- ✅ Teste o endpoint `/webhook/whatsapp` no navegador

### "Mensagens não são recebidas"
- ✅ Verifique se inscreveu nos eventos corretos na Meta
- ✅ Vá em "Configuração do WhatsApp" → "Configuração do webhook" → "Gerenciar"
- ✅ Marque: `messages`, `messaging_postbacks`

### "Não responde automaticamente"
- ✅ Verifique os logs do servidor
- ✅ Teste o endpoint `/test-horario`
- ✅ Confirme que o token de acesso está correto

---

## 🆘 Suporte

Se tiver dúvidas:

1. Verifique os logs: `tail -f gunicorn.log`
2. Teste os endpoints de health
3. Revise as configurações da Meta

---

## 🎯 Próximos Passos

- [ ] Completar verificação do webhook na Meta
- [ ] Testar envio de mensagens
- [ ] Personalizar respostas do chatbot
- [ ] Adicionar integração com banco de dados (opcional)
- [ ] Configurar relatórios de atendimento (opcional)

---

**Criado com ❤️ para Drogaria Cloe**
