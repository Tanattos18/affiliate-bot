# 🤖 Affiliate Bot — Automação de Vendas por Afiliação

> Sistema de automação para publicar ofertas da **Shopee**, **Amazon** e **Mercado Livre** automaticamente no **Telegram**, com suporte semi-automatizado para **WhatsApp**. Stack 100% gratuita, roda localmente no VS Code.

---

## 📁 Estrutura do Projeto

```
affiliate-bot/
├── .env                          # Credenciais (NUNCA versionar!)
├── .env.example                  # Template de variáveis
├── config.py                     # Configurações globais
├── scheduler.py                  # Orquestrador principal
├── requirements.txt              # Dependências Python
│
├── src/
│   ├── fetchers/                 # Busca de produtos por plataforma
│   │   ├── shopee_api.py         # API Shopee Affiliates
│   │   ├── amazon_api.py         # Amazon Product Advertising API v5
│   │   └── ml_manual.py         # Mercado Livre (curadoria manual)
│   │
│   ├── processors/               # Processamento e curadoria
│   │   ├── filter.py             # Deduplicação + scoring
│   │   ├── link_generator.py     # UTM tracking + encurtamento
│   │   └── formatter.py          # Formatação de mensagens
│   │
│   ├── publishers/               # Publicação nos canais
│   │   ├── telegram_bot.py       # Bot Telegram com rate limit
│   │   └── whatsapp_bridge.py    # Preparação para WhatsApp (manual)
│   │
│   └── storage/                  # Persistência e logging
│       ├── sheets_sync.py        # Google Sheets (fallback CSV)
│       └── logger.py             # Logging estruturado com rotação
│
├── logs/                         # Arquivos de log (rotação automática)
├── data/                         # Cache local (CSV fallback)
└── output/whatsapp/              # Mensagens prontas para WA
```

---

## ⚡ Instalação — Passo a Passo

### 1. Requisitos
- Python 3.10+ (testado com 3.14)
- VS Code (ou qualquer terminal)
- Git (opcional)

### 2. Clone e configure o ambiente

```bash
# Clone ou extraia o projeto
cd affiliate-bot

# Crie ambiente virtual (recomendado)
python -m venv .venv

# Ative o ambiente
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Instale dependências
pip install -r requirements.txt

# Observação: Se houver erro com amazon-paapi, use:
pip install python-amazon-paapi
```

### 3. Configure as variáveis de ambiente

```bash
# Copie o template
cp .env.example .env

# Edite com suas credenciais
code .env   # Abre no VS Code
```

---

## 🔑 Credenciais — Guia de Obtenção

### Telegram Bot

1. Abra o Telegram e procure por **@BotFather**
2. Envie `/newbot` e siga as instruções
3. Copie o **token** gerado (ex: `123456:ABCdef...`)
4. Crie um canal público (ex: `@minhasofertasbot`)
5. Adicione o bot ao canal como **Administrador**
6. Obtenha o Chat ID do canal:
   ```
   https://api.telegram.org/bot<SEU_TOKEN>/getUpdates
   ```

### Shopee Affiliates

1. Acesse: https://affiliate.shopee.com.br
2. Registre-se como afiliado
3. Após aprovação, acesse o painel de desenvolvedor
4. Crie um aplicativo e obtenha **App ID** e **Secret**
5. Documentação da API: https://open.shopee.com/documents/v2/openapi/v2/affiliate

### Amazon Associates (PA-API)

1. Acesse: https://affiliate-program.amazon.com.br
2. Crie uma conta de afiliado
3. **Importante:** A PA-API exige mínimo de 3 vendas qualificadas para ativação
4. Após aprovação, acesso: https://affiliate-program.amazon.com/assoc_credentials/home
5. Gere **Access Key** e **Secret Key**
6. Sua **Partner Tag** aparece no painel (ex: `seutag-20`)

> **Nota:** O projeto usa o SDK `python-amazon-paapi` (não o antigo `amazon-paapi`).

### Google Sheets API (gratuita)

1. Acesse: https://console.cloud.google.com
2. Crie um novo projeto
3. Ative as APIs:
   - **Google Sheets API**
   - **Google Drive API**
4. Vá em **Credenciais → Criar Credencial → Conta de Serviço**
5. Baixe o JSON e salve como `credentials.json` na raiz do projeto
6. Crie uma planilha no Google Sheets
7. Compartilhe a planilha com o **e-mail da conta de serviço** (termina em `@...iam.gserviceaccount.com`)
8. Copie o **ID da planilha** (parte da URL entre `/d/` e `/edit`)

### Bit.ly (encurtador gratuito)

1. Crie conta em: https://bitly.com
2. Vá em **Settings → API** e gere um token
3. Plano gratuito: 1.000 links/mês

---

## 🚀 Execução

### Modo Teste (sem publicar de verdade)

```bash
# Garanta que DRY_RUN=true no .env
python scheduler.py --dry-run
```

### Execução única

```bash
python scheduler.py --once
```

### Modo agendado (horários de pico)

```bash
python scheduler.py
```

> O bot executará automaticamente nos horários configurados em `config.py`:
> `12:00, 13:00, 18:30, 20:00, 21:00`

---

## 🛒 Mercado Livre — Fluxo Manual

O ML **não tem API pública de afiliados**. Use este fluxo:

1. Acesse: https://afiliados.mercadolivre.com.br
2. Encontre produtos com boa comissão (7%-12%)
3. Gere o link de afiliado no painel
4. Na sua planilha Google Sheets, aba **Produtos**, adicione:

| id | plataforma | titulo | preco_original | preco_desconto | url_afiliado | status |
|-----|------------|--------|---------------|---------------|-------------|--------|
| ml_001 | mercadolivre | Produto X | 199.90 | 149.90 | https://... | pendente |

5. O bot irá ler os itens com `status=pendente` e publicar automaticamente!

---

## 📊 Google Sheets — Estrutura

O bot cria automaticamente 3 abas:

| Aba | Função |
|-----|--------|
| **Produtos** | Curadoria manual (especialmente ML) |
| **Publicados** | Histórico de tudo que foi publicado |
| **Logs** | Eventos e erros do sistema |

---

## ✅ Checklist de Conformidade

### Shopee
- [x] Usar apenas API oficial de afiliados
- [x] Respeitar rate limits documentados
- [x] Incluir disclaimer de afiliado em todas as mensagens
- [x] Não criar múltiplas contas
- [ ] Verificar ToS atualizado: https://affiliate.shopee.com.br/terms

### Amazon
- [x] Usar apenas PA-API oficial
- [x] Incluir tag de afiliado em todos os links
- [x] Disclosure obrigatório: "Links de afiliado"
- [x] Não manipular cliques ou conversões
- [ ] Verificar Operating Agreement: https://affiliate-program.amazon.com/help/operating/agreement

### Mercado Livre
- [x] **Sem scraping automatizado** (viola ToS)
- [x] Curadoria 100% manual via painel oficial
- [x] Links gerados pelo painel de afiliados
- [ ] Verificar ToS: https://afiliados.mercadolivre.com.br/terms

### WhatsApp
- [x] **Sem envio automatizado em massa**
- [x] Apenas links wa.me/ e mensagens preparadas para envio manual
- [x] Respeitar opt-in dos destinatários
- [x] Telegram como canal primário automatizado

### LGPD
- [x] Nenhum dado pessoal coletado
- [x] Apenas dados públicos de produtos
- [x] Logs sem informações de usuários finais
- [x] Links com UTM não identificam usuários individualmente

---

## 📈 Plano de Validação — 7 Dias

### Dias 1-2: Setup e Testes
```bash
# Rode em dry-run e verifique os logs
python scheduler.py --dry-run --once

# Verifique:
# - Produtos sendo coletados (logs/affiliate_bot.log)
# - Mensagens formatadas corretamente
# - Links sendo gerados com UTM
```

### Dias 3-4: Publicação Limitada
```bash
# Mude DRY_RUN=false no .env
# Limite a 3 produtos por ciclo no scheduler.py
# Monitore o canal Telegram
```

### Dias 5-7: Análise e Ajuste
- Verifique CTR dos links bit.ly no dashboard
- Ajuste keywords com melhor performance
- Optimize horários de publicação
- Ajuste thresholds de score no `filter.py`

### Métricas de Sucesso

| Métrica | Meta 7 dias | Meta 30 dias |
|---------|-------------|--------------|
| Produtos publicados/dia | 5-10 | 15-20 |
| CTR médio nos links | > 2% | > 4% |
| Cliques únicos/dia | > 50 | > 200 |
| Conversões estimadas | 1-3 | 10-20 |
| Receita estimada | R$ 5-30 | R$ 50-300 |

> Comissões variam por plataforma e categoria. Valores acima são estimativas conservadoras.

---

## 🔮 Escalabilidade Futura (Deploy Gratuito)

### Opção 1: Render.com
```yaml
# render.yaml
services:
  - type: worker
    name: affiliate-bot
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python scheduler.py
    plan: free
```

### Opção 2: GitHub Actions (cron)
```yaml
# .github/workflows/bot.yml
on:
  schedule:
    - cron: '0 12,18,20 * * *'  # 12h, 18h, 20h UTC
jobs:
  run-bot:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - run: pip install -r requirements.txt
      - run: python scheduler.py --once
        env:
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          # ... demais secrets
```

### Opção 3: Railway.app
- Deploy via GitHub push automático
- 500 horas grátis/mês no plano free

---

## 🛠️ Troubleshooting

| Erro | Solução |
|------|---------|
| `telegram.error.Unauthorized` | Verifique o token em `.env` |
| `gspread.exceptions.SpreadsheetNotFound` | Compartilhe a planilha com a conta de serviço |
| `ApiException: 429` | Aguarde e ajuste `AMAZON_MAX_RESULTS` |
| `Nenhum produto coletado` | Verifique credenciais e conectividade |
| Mensagem com erro de Markdown | O bot tenta reenvio sem formatação automaticamente |

---

## ⚠️ Disclaimer Legal

Este projeto é para uso educacional e pessoal. O desenvolvedor é responsável por:
- Ler e cumprir os ToS de cada programa de afiliados
- Compliance com a LGPD e leis brasileiras de publicidade
- Não usar para spam, automação de cliques ou fraude
- Incluir disclosure de afiliado em todas as publicações

---

## 📋 Changelog

### v1.0.1 (09/05/2026)
- Corrigido: pacote `amazon-paapi` substituído por `python-amazon-paapi>=6.0.0`
- Atualizado `src/fetchers/amazon_api.py` para usar o novo SDK
- Testado com Python 3.14

---

*Desenvolvido com Python 3.10+ | Stack 100% gratuita | Custo mensal: R$ 0,00*
