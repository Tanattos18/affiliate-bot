# Guia do Projeto - Affiliate Bot

Este arquivo serve como referência para conversas futuras com bots de IA sobre este projeto.

---

## 1. Visão Geral do Projeto

**Affiliate Bot** é um sistema de automação para coleta e publicação de ofertas de afiliados das plataformas:
- Shopee (API oficial)
- Amazon (PA-API)
- Mercado Livre (curadoria manual via planilha)

Publica automaticamente no Telegram com suporte semi-automatizado para WhatsApp.

---

## 2. Estrutura do Projeto

```
affiliate-bot/
├── .env                     # Credenciais (NUNCA versionar!)
├── .gitignore               # Arquivos ignorados pelo git
├── .env.example            # Template de variáveis de ambiente
├── README.md                # Documentação completa
├── config.py                # Configurações globais
├── scheduler.py             # Orquestrador principal (executa o bot)
├── dashboard.py             # Servidor Flask do painel local
├── requirements.txt         # Dependências Python
├── AGENTS.md                # Este guia
├── ideias_melhorias.txt     # 100 ideias de melhorias
├── id_chaves_keys.txt       # Resumo de credenciais (para referência)
├── start_dashboard.bat      # Atalho para iniciar painel (Windows)
│
├── src/
│   ├── fetchers/            # Módulos de busca de produtos
│   │   ├── shopee_api.py    # API Shopee Affiliates
│   │   ├── amazon_api.py    # Amazon Product Advertising API
│   │   └── ml_manual.py     # Mercado Livre (via Sheets)
│   │
│   ├── processors/          # Processamento de dados
│   │   ├── filter.py       # Deduplicação e scoring
│   │   ├── link_generator.py # UTM + encurtamento (bit.ly)
│   │   └── formatter.py    # Formatação de mensagens
│   │
│   ├── publishers/         # Publicação em canais
│   │   ├── telegram_bot.py # Bot Telegram
│   │   └── whatsapp_bridge.py # WhatsApp (manual)
│   │
│   └── storage/             # Persistência e logs
│       ├── logger.py        # Logging com rotação
│       ├── sheets_sync.py   # Google Sheets
│       └── dashboard_sync.py # Dados para o painel
│
├── data/                    # Dados coletados (JSON)
├── output/whatsapp/         # Mensagens prontas para WA
└── logs/                    # Arquivos de log
```

---

## 3. Como Executar

### 3.1 Instalar Dependências

```bash
# Ativar ambiente virtual
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 3.2 Configurar Ambiente

```bash
# Copiar template de variáveis
cp .env.example .env

# Editar com suas credenciais
code .env
```

### 3.3 Painel Local (Dashboard)

```bash
python dashboard.py
```
- Acesse: http://localhost:5000
- Mostra estatísticas, produtos coletados e calendário
- Dados salvos em: `data/produtos_coletados.json` e `data/vendas_publicadas.json`

### 3.4 Executar o Bot (Scheduler)

```bash
# Modo agendado (padrão - executa nos horários configurados)
python scheduler.py

# Executar uma única vez
python scheduler.py --once

# Modo teste (dry-run - não publica)
python scheduler.py --dry-run
```

### 3.5 Horários de Execução
Os horários estão definidos em `config.py`:
```python
SCHEDULE_TIMES = ["12:00", "13:00", "18:30", "20:00", "21:00"]
```
timezone: America/Sao_Paulo

---

## 4. Configuração (.env)

```env
# Modo
DRY_RUN=true                    # true = teste, false = produção

# Telegram
TELEGRAM_BOT_TOKEN=seu_token
TELEGRAM_CHANNEL_ID=@seu_canal

# Shopee
SHOPEE_APP_ID=xxx
SHOPEE_SECRET=xxx

# Amazon
AMAZON_ACCESS_KEY=xxx
AMAZON_SECRET_KEY=xxx
AMAZON_PARTNER_TAG=suatag-20

# Google Sheets
GOOGLE_SHEET_ID=xxx
GOOGLE_CREDENTIALS_FILE=credentials.json

# Bit.ly (encurtador)
BITLY_TOKEN=xxx
```

---

## 5. Comandos Úteis

### Ver logs do bot
```bash
Get-Content logs/affiliate_bot.log -Tail 50
```

### Ver dados coletados (PowerShell)
```bash
Get-Content data/produtos_coletados.json | ConvertFrom-Json | ConvertTo-Json
```

### Limpar dados de teste
```bash
Remove-Item data/produtos_coletados.json -ErrorAction SilentlyContinue
Remove-Item data/vendas_publicadas.json -ErrorAction SilentlyContinue
```

---

## 6. Criar Backup

```bash
Compress-Archive -Path "affiliate-bot\*" -DestinationPath "affiliate-bot-backup.zip"
```

---

## 7. Adicionar Nova Funcionalidade

### Para adicionar ao Dashboard:
1. Edite `dashboard.py`
2. Adicione novas rotas API se necessário (ex: `@app.route("/api/nova_rota")`)
3. Atualize o HTML em `HTML_TEMPLATE`
4. Adicione CSS na seção `<style>` se necessário

### Para modificar o Bot:
1. Edite `scheduler.py` para o fluxo principal
2. Ou edite os módulos em `src/`
3. Teste com: `python scheduler.py --once --dry-run`

---

## 8. Status dos Arquivos Atuais

| Arquivo | Descrição |
|---------|-----------|
| `dashboard.py` | Painel web com Flask (porta 5000) |
| `scheduler.py` | Orquestrador principal do bot |
| `config.py` | Configurações globais |
| `src/storage/dashboard_sync.py` | Salva dados para o painel |
| `data/produtos_coletados.json` | Produtos coletados pelo bot |
| `data/vendas_publicadas.json` | Publicações realizadas |

---

## 9. Checklist de Testes

Ao fazer alterações, verifique:
- [x] `python dashboard.py` inicia sem erros
- [x] Painel accessible em http://localhost:5000
- [x] Bot executa com `python scheduler.py --once --dry-run`
- [x] Dados aparecem no painel após execução
- [x] Calendário funciona ao clicar no botão

---

## 10. Histórico de Alterações

### 09/05/2026 - Instalação de Dependências
- Executado `pip install -r requirements.txt`
- Correção: pacote `amazon-paapi==1.0.6` não existe → substituído por `python-amazon-paapi>=6.0.0`
- Atualizado `src/fetchers/amazon_api.py` para usar novo SDK
- Testado: `python scheduler.py --dry-run --once` executa com sucesso

### 09/05/2026 - Criação do Bot Telegram
- Bot criado: @ofertas360_bot
- Token: 8606912365:AAGS8sfu7fdrueFBJ8z7cUK8-Mk0T6GtrQc
- Canal: @ofertas360_bot

### Dependências Instaladas
```
APScheduler, colorlog, flask, gspread, google-auth, pandas,
pyshorteners, python-amazon-paapi, python-dotenv, python-telegram-bot,
requests, tenacity, python-dateutil
```

---

## 11. Credenciais Atuais

### Telegram
- Bot: @ofertas360_bot
- Canal: @ofertas360_bot
- Token: 8606912365:AAGS8sfu7fdrueFBJ8z7cUK8-Mk0T6GtrQc

### Shopee
- Status: Pendente configuração
- Necessário: App ID, Secret, Affiliate ID

### Amazon
- Status: Pendente configuração
- Necessário: Access Key, Secret Key, Partner Tag

### Google Sheets
- Status: Pendente configuração
- Necessário: credentials.json e Sheet ID

### Bit.ly
- Status: Pendente configuração
- Necessário: Token da API

---

## 12. Contato/Contexto

Este projeto foi desenvolvido por **Joás Santana** em 2026.
Stack: Python 3.10+, Flask, APScheduler, Telegram Bot API

---

*Este guia foi criado para ajudar agentes de IA a entender o projeto rapidamente.*