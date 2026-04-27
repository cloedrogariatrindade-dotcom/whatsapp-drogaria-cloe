# 🤖 WhatsApp Business - Automação Drogaria Cloe

Sistema de resposta automática para WhatsApp Business com controle de horário de atendimento.

---

## 🎯 O Que Faz?

- ✅ Responde automaticamente **fora do horário** com mensagem padrão
- ✅ Responde com **chatbot inteligente** dentro do horário
- ✅ Controla horários: Seg-Sex 8-20h, Sáb 9-20h, Dom 9-14h
- ✅ Marca mensagens como lidas
- ✅ Logs completos de conversas

---

## 🚀 Início Rápido

### 1️⃣ Complete no Facebook/Meta

Na tela de configuração do webhook:

**URL de callback:**
```
https://drogariacloe.com/webhook/whatsapp
```

**Token de verificação:**
```
_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ
```

Clique em **"Verificar e Salvar"**

### 2️⃣ Copie Seu Token de Acesso

Na mesma página da Meta, copie o **Token de Acesso** (Access Token) e guarde.

### 3️⃣ Configure o Sistema

Edite o arquivo `app.py` e substitua:

```python
WHATSAPP_TOKEN = "COLE_SEU_TOKEN_AQUI"  # ← Cole aqui seu token
```

### 4️⃣ Hospede o Sistema

**Opção Fácil - Railway.app (Grátis):**

1. https://railway.app
2. New Project → Deploy from GitHub
3. Configure variáveis:
   - `WHATSAPP_TOKEN`: [seu token]
   - `VERIFY_TOKEN`: `_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ`
   - `PHONE_NUMBER_ID`: `111747642811588`

**Opção Servidor Próprio:**

```bash
pip install -r requirements.txt
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### 5️⃣ Teste

Acesse: `https://drogariacloe.com/health`

Envie mensagem no WhatsApp para testar!

---

## 🌐 Deploy no Render.com

### 📖 Guia Completo de Deploy

Para fazer deploy completo do sistema no Render.com, siga nosso **[Guia Interativo de Deploy](GUIA_DEPLOY_RENDER.html)**

O guia inclui:
- ✅ Passo a passo ilustrado
- ✅ Configuração de variáveis de ambiente
- ✅ Setup do webhook no Meta/Facebook
- ✅ Configuração de domínio personalizado
- ✅ Solução de problemas comuns
- ✅ Como atualizar o código depois

### 🚀 Deploy Rápido (Resumo)

**1. Prepare o repositório GitHub:**
```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/whatsapp-webhook.git
git push -u origin main
```

**2. No Render.com:**
- Crie conta em [render.com](https://render.com)
- New + → Blueprint
- Conecte seu repositório GitHub
- O arquivo `render.yaml` já está configurado!

**3. Configure as variáveis de ambiente:**

| Variável | Onde Conseguir |
|----------|----------------|
| `WHATSAPP_TOKEN` | Meta Developers → Seu App → WhatsApp → API Setup |
| `PHONE_NUMBER_ID` | Meta Developers → Seu App → WhatsApp → API Setup |
| `VERIFY_TOKEN` | Você cria uma senha (ex: `drogariacloe2024`) |

**4. Configure o webhook no Meta:**
- URL: `https://SEU-SERVICO.onrender.com/webhook`
- Verify Token: Mesmo valor que você configurou acima
- Subscribe: `messages`

### 📚 Documentação Adicional

- **[GUIA_DEPLOY_RENDER.html](GUIA_DEPLOY_RENDER.html)** - Guia visual completo e interativo
- **[DEPLOY_CHECKLIST.md](DEPLOY_CHECKLIST.md)** - Checklist passo a passo
- **[VARIAVEIS_AMBIENTE.md](VARIAVEIS_AMBIENTE.md)** - Guia completo de variáveis

### 💡 Dicas Importantes

- **Plano Free:** Serviço "dorme" após 15 min sem uso (primeira mensagem pode demorar)
- **Plano Starter ($7/mês):** Sempre ativo, ideal para produção
- **Auto-deploy:** Cada push no GitHub atualiza automaticamente o serviço
- **Logs:** Acesse no Dashboard do Render para debug

---

## 📝 Personalizar Respostas

Edite a função `processar_mensagem_atendimento()` no arquivo `app.py`.

Exemplos já incluídos:
- Saudações → Menu de opções
- Consulta de medicamentos
- Fazer pedidos
- Horários e endereço

---

## 🖼️ Promoções, Encartes e Imagens

### Catálogo temporariamente desabilitado no bot

Quando o cliente envia mensagens como **"catálogo"**, **"produtos"**, **"preços"** ou perguntas de valor, o bot responde com:

> "No momento, para consultar produtos e preços, é só falar com nossa equipe! 😊 Digite 'atendente' ou me conte o que você precisa que te ajudo a conectar com um farmacêutico!"

### Disparo automático de encartes/promoções no WhatsApp

Se o cliente enviar palavras como:
- `promoções`
- `ofertas`
- `encarte`
- `descontos`

O bot responde:
- **"Olha só nossas promoções desta semana! 🎉"**
- e envia as imagens das promoções vigentes (com prioridade para `encarte_semanal`).

### Arquivo de promoções

Arquivo: `promocoes.json`

Estrutura de cada item em `promocoes`:
- `titulo`
- `descricao`
- `url_imagem`
- `ativa` (`true`/`false`)
- `data_inicio` (`YYYY-MM-DD`)
- `data_fim` (`YYYY-MM-DD`)
- `categoria` (`encarte_semanal`, `promocao`, `produto_destaque`, `novidade`)

### Endpoints administrativos

- `POST /admin/adicionar-promocao`
  - Cadastra nova promoção via JSON
- `GET /admin/promocoes`
  - Lista todas as promoções cadastradas
- `PUT /admin/promocao/<id>/ativar`
  - Ativa/desativa promoção (pode enviar `{"ativa": true|false}`)
- `DELETE /admin/promocao/<id>`
  - Remove promoção
- `POST /admin/upload-imagem`
  - Upload de arquivo de imagem
- `GET /imagens/promocoes/<filename>`
  - Serve imagem localmente
- `GET /admin/promocoes-ui`
  - Interface web simples para gestão

### Upload de encartes/imagens

- Campo esperado no upload: `imagem` (multipart/form-data)
- Diretório de armazenamento: `uploads/promocoes/`
- URL é gerada automaticamente após upload

### Formato de imagem recomendado

- Formatos: **JPG, JPEG, PNG, WEBP**
- Tamanho máximo: **5MB**
- Recomendação prática: imagens quadradas ou verticais com boa legibilidade no celular

## 📚 Documentação Completa

Veja `GUIA_INSTALACAO.md` para instruções detalhadas.

---

## 🆘 Ajuda

**Webhook não verifica:**
- Confirme que o servidor está rodando
- Teste: `https://drogariacloe.com/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=_fc-RmdJR4Yre31lBctiqGPVP9B2TizYdVxgz3N4xiQ&hub.challenge=test`
- Deve retornar: `test`

**Não recebe mensagens:**
- Vá na Meta: Configuração → Webhook → Gerenciar
- Marque: `messages` e `messaging_postbacks`

**Não responde:**
- Verifique logs
- Teste: `https://drogariacloe.com/test-horario`
- Confirme que o token está correto

---

**Sistema pronto para uso! 🎉**
