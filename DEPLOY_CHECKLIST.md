# ✅ Checklist de Deploy - WhatsApp Webhook no Render.com

## 📋 Pré-Deploy (Antes de Começar)

- [ ] Tenho conta no GitHub
- [ ] Tenho conta no Meta for Developers (Facebook Developers)
- [ ] Configurei o WhatsApp Business API no Meta
- [ ] Obtive o WHATSAPP_TOKEN
- [ ] Obtive o PHONE_NUMBER_ID
- [ ] Criei um VERIFY_TOKEN (senha qualquer)
- [ ] Código está pronto e testado localmente

---

## 🚀 Deploy no Render.com

### Parte 1: Criar Conta e Preparar Repositório

- [ ] Criei conta no Render.com
- [ ] Conectei minha conta GitHub ao Render
- [ ] Código está no repositório GitHub
- [ ] Arquivo `render.yaml` está na raiz do projeto
- [ ] Arquivo `requirements.txt` está atualizado
- [ ] Fiz commit e push de todos os arquivos

### Parte 2: Fazer Deploy

- [ ] Cliquei em "New +" → "Blueprint" no Dashboard do Render
- [ ] Selecionei o repositório correto
- [ ] Render detectou o arquivo `render.yaml`
- [ ] Cliquei em "Apply" para iniciar o deploy
- [ ] Aguardei o deploy terminar (3-10 minutos)
- [ ] Recebi a URL do serviço (ex: `https://whatsapp-webhook-xxxx.onrender.com`)
- [ ] Testei a URL no navegador (deve mostrar mensagem de que está rodando)

### Parte 3: Configurar Variáveis de Ambiente

- [ ] Acessei meu serviço no Dashboard do Render
- [ ] Fui para a aba "Environment"
- [ ] Adicionei variável `WHATSAPP_TOKEN` com o valor correto
- [ ] Adicionei variável `PHONE_NUMBER_ID` com o valor correto
- [ ] Adicionei variável `VERIFY_TOKEN` com o valor que criei
- [ ] Serviço reiniciou automaticamente
- [ ] Aguardei reinicialização completa (1-2 minutos)

---

## 🔗 Configurar Webhook no Meta

- [ ] Acessei Meta for Developers (developers.facebook.com)
- [ ] Entrei no meu app WhatsApp
- [ ] Fui para WhatsApp → Configuration
- [ ] Encontrei a seção "Webhooks"
- [ ] Cliquei em "Edit" ou "Configure webhooks"
- [ ] Preenchi Callback URL: `https://SEU-SERVICO.onrender.com/webhook`
- [ ] Preenchi Verify Token com o mesmo valor que configurei no Render
- [ ] Cliquei em "Verify and Save"
- [ ] Webhook foi verificado com sucesso ✅
- [ ] Marquei o campo "messages" como subscribed
- [ ] Salvei as configurações

---

## 🧪 Testar o Sistema

### Teste 1: Verificar Serviço Online
- [ ] Acessei `https://SEU-SERVICO.onrender.com/` no navegador
- [ ] Vi mensagem confirmando que está rodando

### Teste 2: Enviar Mensagem de Teste
- [ ] Abri WhatsApp no celular
- [ ] Mandei "Oi" para o número de teste configurado
- [ ] Recebi resposta automática ✅

### Teste 3: Testar Comando de Promoções
- [ ] Mandei "promoções" no WhatsApp
- [ ] Recebi lista de promoções (ou mensagem de que não há promoções)

### Teste 4: Verificar Logs
- [ ] Acessei Dashboard do Render → Meu Serviço → Logs
- [ ] Vi que as mensagens estão sendo recebidas nos logs
- [ ] Não há erros em vermelho

---

## 🎁 Configurar Painel de Promoções

- [ ] Acessei `https://SEU-SERVICO.onrender.com/admin`
- [ ] Painel administrativo carregou corretamente
- [ ] Adicionei uma promoção de teste
- [ ] Fiz upload de imagem de teste
- [ ] Salvei a promoção
- [ ] Testei comando "promoções" no WhatsApp novamente
- [ ] Recebi a promoção que acabei de adicionar ✅

---

## 🌐 Domínio Personalizado (Opcional)

- [ ] Escolhi subdomínio (ex: api.drogariacloe.com)
- [ ] No Render: Settings → Custom Domains → Add Custom Domain
- [ ] Copiei as configurações DNS fornecidas pelo Render
- [ ] Acessei painel do meu provedor de domínio
- [ ] Adicionei registro CNAME apontando para o Render
- [ ] Aguardei propagação DNS (10 minutos a 48 horas)
- [ ] Testei acesso pelo domínio personalizado
- [ ] SSL foi ativado automaticamente (HTTPS) 🔒
- [ ] Atualizei Callback URL no Meta com o novo domínio

---

## ⚙️ Configurações Finais

- [ ] Configurei plano adequado (Free ou Starter)
- [ ] Se Free: Estou ciente que o serviço dorme após 15 min sem uso
- [ ] Se necessário, configurei serviço de ping (UptimeRobot)
- [ ] Gerei token de longa duração no Meta (para não expirar em 24h)
- [ ] Atualizei WHATSAPP_TOKEN com o token de longa duração
- [ ] Documentei todas as configurações importantes
- [ ] Salvei credenciais em local seguro

---

## 📊 Monitoramento e Manutenção

- [ ] Salvei URL do Dashboard do Render nos favoritos
- [ ] Salvei URL do painel admin nos favoritos
- [ ] Configurei alertas/notificações no Render (se disponível)
- [ ] Testei processo de atualização (commit → push → auto-deploy)
- [ ] Sei como ver logs em caso de problemas
- [ ] Sei como fazer rollback se necessário

---

## 🎉 Deploy Completo!

Parabéns! Se você marcou todos os itens acima, seu sistema está completamente funcional e pronto para uso em produção!

### ⏭️ Próximos Passos

- [ ] Adicionar mais promoções no painel
- [ ] Divulgar número do WhatsApp para clientes
- [ ] Monitorar uso e performance
- [ ] Coletar feedback dos usuários
- [ ] Implementar melhorias conforme necessário

---

## 🆘 Em Caso de Problemas

Se algo não funcionou, consulte:
1. **Seção 8 do Guia Completo** - Solução de Problemas
2. **Logs no Render** - Dashboard → Seu Serviço → Logs
3. **Documentação do Render** - render.com/docs
4. **Documentação do WhatsApp API** - developers.facebook.com/docs/whatsapp

---

**📅 Data do Deploy:** _______________  
**🔗 URL do Serviço:** _______________  
**👤 Responsável:** _______________  

---

**Dica:** Imprima ou salve este checklist e marque os itens conforme avança no processo!
