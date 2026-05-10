"""
src/fetchers/amazon_api.py
Busca produtos via Amazon Product Advertising API v5.

Como obter acesso:
1. Crie conta em: https://affiliate-program.amazon.com.br
2. Após 3 vendas qualificadas, solicite acesso à PA-API em:
   https://affiliate-program.amazon.com/assoc_credentials/home
3. Gere Access Key + Secret Key no painel de credenciais.

IMPORTANTE: A PA-API exige pelo menos 3 vendas qualificadas nos últimos 30 dias
para manter o acesso ativo. Sem isso, o acesso é suspenso automaticamente.
"""

import logging
import time
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

try:
    from amazon_paapi import AmazonApi
    PAAPI_AVAILABLE = True
except ImportError:
    PAAPI_AVAILABLE = False
    logger.warning("[Amazon] SDK não disponível. Use: pip install python-amazon-paapi")

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config


def fetch_amazon_products(keywords: Optional[List[str]] = None) -> List[Dict]:
    """
    Busca produtos na Amazon PA-API v5.
    Requer credenciais válidas e conta de afiliado ativa.

    Args:
        keywords: Lista de termos de busca.

    Returns:
        Lista de produtos normalizados.
    """
    if not PAAPI_AVAILABLE:
        logger.error("[Amazon] SDK não disponível. Retornando lista vazia.")
        return []

    if not all([config.AMAZON_ACCESS_KEY, config.AMAZON_SECRET_KEY, config.AMAZON_PARTNER_TAG]):
        logger.warning("[Amazon] Credenciais não configuradas. Retornando lista vazia.")
        return []

    keywords = keywords or config.AMAZON_KEYWORDS
    all_products = []

    country_map = {
        "br": "br",
        "us": "com",
        "uk": "co.uk",
        "de": "de",
        "fr": "fr",
        "it": "it",
        "es": "es",
        "jp": "co.jp",
        "ca": "ca",
        "in": "in",
        "mx": "com.mx",
        "au": "com.au",
    }
    country = country_map.get(config.AMAZON_REGION, "br")

    try:
        amazon = AmazonApi(
            key=config.AMAZON_ACCESS_KEY,
            secret=config.AMAZON_SECRET_KEY,
            tag=config.AMAZON_PARTNER_TAG,
            country=country
        )
    except Exception as e:
        logger.error(f"[Amazon] Erro ao inicializar API: {e}")
        return []

    for keyword in keywords:
        logger.info(f"[Amazon] Buscando: '{keyword}'")

        try:
            response = amazon.search_items(
                keywords=keyword,
                item_count=config.AMAZON_MAX_RESULTS
            )

            if not response or not response.get('data'):
                logger.info(f"[Amazon] Nenhum resultado para '{keyword}'")
                continue

            items = response.get('data', [])
            logger.info(f"[Amazon] '{keyword}' → {len(items)} itens")

            for item in items:
                try:
                    title = item.get('title', '')
                    price = float(item.get('price', {}).get('amount', 0) or 0)
                    rating = float(item.get('rating', 0) or 0)
                    asin = item.get('asin', '')
                    url = item.get('url', '')

                    if rating < config.AMAZON_MIN_RATING:
                        continue

                    normalized = {
                        "id": f"amazon_{asin}",
                        "plataforma": "amazon",
                        "titulo": title[:120] if title else "Sem título",
                        "preco_original": price,
                        "preco_desconto": price,
                        "percentual_desconto": 0,
                        "comissao": _estimate_commission(item),
                        "rating": rating,
                        "vendas": 0,
                        "url_original": url,
                        "url_afiliado": url,
                        "imagem": item.get('image', ''),
                        "categoria_id": "",
                        "keyword_origem": keyword,
                        "asin": asin,
                    }
                    all_products.append(normalized)
                except Exception as e:
                    logger.debug(f"[Amazon] Erro ao processar item: {e}")
                    continue

        except Exception as e:
            logger.error(f"[Amazon] Erro na busca de '{keyword}': {e}")
            if "429" in str(e) or "rate" in str(e).lower():
                logger.warning("[Amazon] Rate limit. Aguardando 60s...")
                time.sleep(60)
        except Exception as e:
            logger.exception(f"[Amazon] Erro inesperado em '{keyword}': {e}")

        time.sleep(1.5)

    logger.info(f"[Amazon] Total coletado: {len(all_products)} produtos")
    return all_products


def _estimate_commission(item) -> float:
    """
    Estima comissão baseada na categoria do produto.
    A Amazon paga de 1% a 10% dependendo da categoria.
    Referência: https://affiliate-program.amazon.com.br/help/node/topic/GRXPHT8U84RAYDXZ
    """
    # Mapeamento simplificado de categorias → comissões típicas
    commission_map = {
        "Electronics": 3.0,
        "Fashion": 7.0,
        "Books": 4.5,
        "Home": 5.0,
        "Sports": 5.0,
        "Beauty": 7.0,
        "Toys": 5.0,
        "default": 4.0,
    }
    return commission_map.get("default", 4.0)


# ---- MODO DEMO ----
def fetch_amazon_demo() -> List[Dict]:
    """Dados fictícios para testes sem credenciais."""
    return [
        {
            "id": "amazon_B09G9BL5CP",
            "plataforma": "amazon",
            "titulo": "Echo Dot (5ª Geração) Smart Speaker com Alexa - Cor Antracite",
            "preco_original": 349.00,
            "preco_desconto": 249.00,
            "percentual_desconto": 29,
            "comissao": 3.0,
            "rating": 4.7,
            "vendas": 0,
            "url_original": "https://www.amazon.com.br/dp/B09G9BL5CP?tag=suatag-20",
            "url_afiliado": "https://www.amazon.com.br/dp/B09G9BL5CP?tag=suatag-20",
            "imagem": "",
            "categoria_id": "Electronics",
            "keyword_origem": "echo dot",
            "asin": "B09G9BL5CP",
        },
    ]
