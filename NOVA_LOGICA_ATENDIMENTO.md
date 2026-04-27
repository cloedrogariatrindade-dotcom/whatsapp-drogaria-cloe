# 🧠 Nova Lógica de Atendimento Humano (Apenas Dentro do Horário)

> Documento visual da mudança aplicada no webhook do WhatsApp.

---

## 🎯 Objetivo da mudança

Garantir que **qualquer pedido de atendimento humano só seja processado dentro do horário de atendimento**.

---

## 🔄 1) Mudança realizada (Antes vs Depois)

### 🕐 Antes (comportamento antigo)
- O sistema podia avaliar pedido de atendente (`"3"`, `"falar com atendente"`, etc.) **antes** da regra de horário.
- Isso permitia registrar/encaminhar solicitação humana em momentos indevidos (dependendo do fluxo).

### ✅ Depois (comportamento atual)
- A ordem foi invertida no `webhook_receive()`:
  1. **Primeiro verifica horário** (`esta_em_horario_atendimento()`)
  2. Se estiver fora do horário: responde mensagem padrão e **não registra solicitação de atendente**
  3. Só dentro do horário avalia `detectar_solicitacao_humano()` e chama `processar_solicitacao_atendimento_humano()`
- A função `processar_solicitacao_atendimento_humano()` ficou mais simples e registra com status:
  - `pendente_dentro_horario`

> ℹ️ Observação: a mensagem pode continuar exibindo a opção “Digite 3 para falar com atendente”, porém **fora do horário esse pedido não é processado para encaminhamento humano**.

---

## 🧭 2) Fluxograma da nova lógica

```mermaid
flowchart TD
    A[📩 Mensagem recebida no webhook] --> B{🕐 Está em horário de atendimento?}

    B -- Não --> C[📤 Retorna mensagem de fora do horário]
    C --> D[🚫 Não registra solicitação humana]
    D --> Z[Fim]

    B -- Sim --> E{🙋 Mensagem pede atendente humano?}
    E -- Sim --> F[💾 Salva solicitação com status pendente_dentro_horario]
    F --> G[🔔 Notifica atendente (log)]
    G --> H[📤 Envia resposta de encaminhamento]
    H --> Z

    E -- Não --> I[🤖 Processa fluxo normal do chatbot]
    I --> J[📤 Envia resposta automática]
    J --> Z
```

---

## 🧪 3) Exemplos práticos de cada cenário

### Cenário A — Fora do horário + pedido de atendente
- **Entrada:** `"Quero falar com atendente"`
- **Horário:** 22:00 (segunda)
- **Resultado esperado:** mensagem de fora do horário
- **Registro em /tmp/solicitacoes_atendimento.json:** ❌ **Não**

### Cenário B — Fora do horário + mensagem comum
- **Entrada:** `"Oi, tem dipirona?"`
- **Horário:** 22:05 (segunda)
- **Resultado esperado:** mensagem de fora do horário
- **Registro de atendimento humano:** ❌ **Não**

### Cenário C — Dentro do horário + pedido de atendente
- **Entrada:** `"3"`
- **Horário:** 10:00 (segunda)
- **Resultado esperado:** encaminhamento para humano
- **Registro em arquivo:** ✅ **Sim** (`pendente_dentro_horario`)

### Cenário D — Dentro do horário + mensagem comum
- **Entrada:** `"Olá, quero fazer um pedido"`
- **Horário:** 10:05 (segunda)
- **Resultado esperado:** resposta normal do chatbot
- **Registro de atendimento humano:** ❌ **Não**

---

## 🛠️ 4) Como testar o sistema

### Opção 1 — Script automatizado (recomendado)
No diretório do projeto:

```bash
python3 testar_atendimento_humano.py
```

Você verá os 4 cenários acima e se houve gravação de solicitação.

### Opção 2 — Teste por endpoints HTTP
Com o app rodando (`python3 app.py`):

#### Verificar saúde e horário
```bash
curl -s http://127.0.0.1:8000/health | jq
curl -s http://127.0.0.1:8000/test-horario | jq
```

#### Testar detecção de humano isoladamente
```bash
curl -s -X POST http://127.0.0.1:8000/test-deteccao-humano \
  -H "Content-Type: application/json" \
  -d '{"mensagem":"quero falar com atendente"}' | jq
```

#### Ver solicitações registradas
```bash
curl -s http://127.0.0.1:8000/solicitacoes | jq
```

> ⚠️ Nota importante: este `127.0.0.1/localhost` é do servidor onde o app está rodando.

---

## 📊 5) Tabela de comparação de comportamentos

| Situação | Antes | Depois (atual) |
|---|---|---|
| Pedido de atendente fora do horário | Poderia cair em fluxo de atendente (dependendo da ordem) | Sempre bloqueado pela regra de horário ✅ |
| Mensagem comum fora do horário | Mensagem de fora do horário | Mensagem de fora do horário (sem mudança) |
| Pedido de atendente dentro do horário | Encaminha para humano | Encaminha para humano + salva `pendente_dentro_horario` ✅ |
| Mensagem comum dentro do horário | Chatbot responde normalmente | Chatbot responde normalmente |
| Prioridade de decisão | Variável/menos explícita | **Horário primeiro**, depois intenção de humano ✅ |

---

## ✅ Resumo executivo

A nova lógica deixa o comportamento **previsível e seguro**:
- 🕐 **Horário vem primeiro**
- 🙋 Atendimento humano **só dentro do expediente**
- 💾 Registros ficam consistentes com status claro
- 🧪 Testes cobrem os principais cenários
