"""
config.py - Configurações globais do Affiliate Bot
Centraliza todas as constantes, filtros e parâmetros de execução.
"""

import os
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env
load_dotenv()

# ============================================================
# MODO DE EXECUÇÃO
# ============================================================
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# ============================================================
# TELEGRAM
# ============================================================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "")
TELEGRAM_RATE_LIMIT_SECONDS = 60  # Mínimo de 60s entre mensagens (evita flood)
TELEGRAM_MAX_RETRIES = 3           # Tentativas em caso de erro 429

# ============================================================
# SHOPEE AFFILIATES
# ============================================================
SHOPEE_APP_ID = os.getenv("SHOPEE_APP_ID", "")
SHOPEE_SECRET = os.getenv("SHOPEE_SECRET", "")
SHOPEE_AFFILIATE_ID = os.getenv("SHOPEE_AFFILIATE_ID", "")
SHOPEE_API_BASE = "https://open-api.affiliate.shopee.com.br/graphql"

# Filtros de qualidade Shopee
SHOPEE_MIN_COMMISSION = 5.0        # % mínima de comissão
SHOPEE_MIN_RATING = 4.0            # Avaliação mínima (0-5)
SHOPEE_MIN_SALES = 100             # Vendas mínimas históricas
SHOPEE_MAX_RESULTS = 20            # Produtos por busca

# Palavras-chave padrão para busca (personalize!)
SHOPEE_KEYWORDS = [
    "fone de ouvido bluetooth",
    "tênis masculino",
    "smartwatch",
    "carregador portatil",
    "mouse gamer",
    "mochila notebook",
    "camiseta",
    "perfume importado",
    "skincare",
    "air fryer",
]

# ============================================================
# AMAZON ASSOCIATES
# ============================================================
AMAZON_ACCESS_KEY = os.getenv("AMAZON_ACCESS_KEY", "")
AMAZON_SECRET_KEY = os.getenv("AMAZON_SECRET_KEY", "")
AMAZON_PARTNER_TAG = os.getenv("AMAZON_PARTNER_TAG", "")
AMAZON_REGION = os.getenv("AMAZON_REGION", "br")
AMAZON_HOST = "webservices.amazon.com.br"

# Filtros de qualidade Amazon
AMAZON_MIN_RATING = 4.0
AMAZON_CATEGORIES = ["Electronics", "Fashion", "Home", "Sports"]
AMAZON_MAX_RESULTS = 10

# Keywords Amazon
AMAZON_KEYWORDS = [
    "fone de ouvido sem fio",
    "kindle",
    "echo dot",
    "smartwatch samsung",
    "notebook",
]

# ============================================================
# GOOGLE SHEETS
# ============================================================
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
SHEET_PRODUCTS = os.getenv("SHEET_PRODUCTS", "Produtos")
SHEET_PUBLISHED = os.getenv("SHEET_PUBLISHED", "Publicados")
SHEET_LOGS = os.getenv("SHEET_LOGS", "Logs")

# Colunas esperadas na aba "Produtos" do Google Sheets
SHEET_COLUMNS = [
    "id", "plataforma", "titulo", "preco_original", "preco_desconto",
    "percentual_desconto", "comissao", "rating", "vendas",
    "url_original", "url_afiliado", "url_curta", "status",
    "data_adicao", "publicado_em", "utm_source"
]

# ============================================================
# ENCURTADOR DE LINKS
# ============================================================
BITLY_TOKEN = os.getenv("BITLY_TOKEN", "")
BITLY_API = "https://api-ssl.bitly.com/v3/shorten"

# ============================================================
# AGENDAMENTO (horários de pico)
# ============================================================
SCHEDULE_TIMES = [
    "12:00",  # Almoço
    "13:00",
    "18:30",  # Fim do expediente
    "20:00",  # Prime time
    "21:00",
]

# ============================================================
# LOGGING
# ============================================================
LOG_FILE = "logs/affiliate_bot.log"
LOG_MAX_BYTES = 5 * 1024 * 1024   # 5 MB por arquivo de log
LOG_BACKUP_COUNT = 3               # Manter 3 arquivos de backup

# ============================================================
# MENSAGENS E FORMATAÇÃO
# ============================================================
DISCLAIMER = "\n\n⚠️ _Links com comissão de afiliado. Preços podem mudar._"
HASHTAGS = {
    "shopee": "#Shopee #Oferta #Promoção",
    "amazon": "#Amazon #Oferta #Desconto",
    "mercadolivre": "#MercadoLivre #ML #Promoção",
}

# Emojis por categoria
EMOJIS = {
    "eletronicos": "🎧",
    "moda": "👟",
    "casa": "🏠",
    "esporte": "⚽",
    "beleza": "💄",
    "informatica": "💻",
    "default": "🛒",
}
