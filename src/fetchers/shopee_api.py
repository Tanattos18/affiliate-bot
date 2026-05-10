"""
src/fetchers/shopee_api.py
Busca produtos via API oficial de afiliados da Shopee.

Documentação: https://affiliate.shopee.com.br/documentation
IMPORTANTE: Respeite os limites de rate da API (max ~100 req/min).
"""

import hashlib
import hmac
import json
import time
import logging
import requests
from typing import List, Dict, Optional

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

logger = logging.getLogger(__name__)


def _generate_signature(app_id: str, secret: str, payload: str) -> tuple:
    """
    Gera assinatura HMAC-SHA256 para autenticação na API Shopee.
    Retorna (timestamp, signature).
    """
    timestamp = int(time.time())
    base_string = f"{app_id}{timestamp}{payload}"
    signature = hmac.new(
        secret.encode("utf-8"),
        base_string.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()
    return timestamp, signature


def fetch_shopee_products(keywords: Optional[List[str]] = None) -> List[Dict]:
    """
    Busca produtos na API de afiliados da Shopee por palavras-chave.
    Filtra por comissão mínima, rating e volume de vendas.

    Args:
        keywords: Lista de termos de busca. Usa config padrão se None.

    Returns:
        Lista de dicionários com dados normalizados dos produtos.
    """
    if not config.SHOPEE_APP_ID or not config.SHOPEE_SECRET:
        logger.warning("Credenciais Shopee não configuradas. Retornando lista vazia.")
        return []

    keywords = keywords or config.SHOPEE_KEYWORDS
    all_products = []

    for keyword in keywords:
        logger.info(f"[Shopee] Buscando: '{keyword}'")

        # Payload GraphQL para busca de produtos com afiliado
        query = """
        query getProductOffer($keyword: String!, $limit: Int!, $minCommission: Float!) {
          productOffer(keyword: $keyword, limit: $limit, filter: {
            minCommissionRate: $minCommission
          }) {
            nodes {
              itemId
              shopId
              itemName
              priceMin
              priceMax
              sales
              ratingStar
              commissionRate
              offerLink
              imageUrl
              categoryId
            }
          }
        }
        """

        variables = {
            "keyword": keyword,
            "limit": config.SHOPEE_MAX_RESULTS,
            "minCommission": config.SHOPEE_MIN_COMMISSION / 100,
        }

        payload = json.dumps({"query": query, "variables": variables})
        timestamp, signature = _generate_signature(
            config.SHOPEE_APP_ID,
            config.SHOPEE_SECRET,
            payload
        )

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"SHA256 Credential={config.SHOPEE_APP_ID},Timestamp={timestamp},Signature={signature}",
        }

        try:
            response = requests.post(
                config.SHOPEE_API_BASE,
                headers=headers,
                data=payload,
                timeout=15
            )
            response.raise_for_status()
            data = response.json()

            nodes = data.get("data", {}).get("productOffer", {}).get("nodes", [])
            logger.info(f"[Shopee] '{keyword}' → {len(nodes)} produtos encontrados")

            for item in nodes:
                # Filtragem adicional no cliente
                rating = float(item.get("ratingStar", 0))
                sales = int(item.get("sales", 0))

                if rating < config.SHOPEE_MIN_RATING:
                    continue
                if sales < config.SHOPEE_MIN_SALES:
                    continue

                price = float(item.get("priceMin", 0)) / 100000  # Shopee usa centavos×1000
                commission = float(item.get("commissionRate", 0)) * 100

                normalized = {
                    "id": f"shopee_{item['itemId']}_{item['shopId']}",
                    "plataforma": "shopee",
                    "titulo": item.get("itemName", "")[:120],  # Limita tamanho
                    "preco_original": price,
                    "preco_desconto": price,  # Shopee já retorna preço com desconto
                    "percentual_desconto": 0,
                    "comissao": commission,
                    "rating": rating,
                    "vendas": sales,
                    "url_original": item.get("offerLink", ""),
                    "url_afiliado": item.get("offerLink", ""),  # Já inclui ID de afiliado
                    "imagem": item.get("imageUrl", ""),
                    "categoria_id": item.get("categoryId", ""),
                    "keyword_origem": keyword,
                }
                all_products.append(normalized)

        except requests.exceptions.Timeout:
            logger.error(f"[Shopee] Timeout na busca de '{keyword}'")
        except requests.exceptions.HTTPError as e:
            logger.error(f"[Shopee] Erro HTTP {e.response.status_code}: {e}")
        except Exception as e:
            logger.exception(f"[Shopee] Erro inesperado em '{keyword}': {e}")

        # Rate limiting: aguarda 2 segundos entre keywords
        time.sleep(2)

    logger.info(f"[Shopee] Total coletado: {len(all_products)} produtos")
    return all_products


# ---- MODO DEMO (quando API não está disponível) ----
def fetch_shopee_demo() -> List[Dict]:
    """
    Retorna dados fictícios para testes sem credenciais.
    Use apenas em desenvolvimento (DRY_RUN=true).
    """
    return [
        {
            "id": "shopee_demo_001",
            "plataforma": "shopee",
            "titulo": "Fone de Ouvido Bluetooth TWS 5.0 com Cancelamento de Ruído",
            "preco_original": 89.90,
            "preco_desconto": 54.90,
            "percentual_desconto": 39,
            "comissao": 8.5,
            "rating": 4.8,
            "vendas": 15420,
            "url_original": "https://shopee.com.br/product/demo1",
            "url_afiliado": "https://shope.ee/demo1_afiliado",
            "imagem": "",
            "categoria_id": "11000",
            "keyword_origem": "fone bluetooth",
        },
        {
            "id": "shopee_demo_002",
            "plataforma": "shopee",
            "titulo": "Tênis Masculino Casual Confortável Couro PU",
            "preco_original": 159.90,
            "preco_desconto": 79.90,
            "percentual_desconto": 50,
            "comissao": 12.0,
            "rating": 4.6,
            "vendas": 8930,
            "url_original": "https://shopee.com.br/product/demo2",
            "url_afiliado": "https://shope.ee/demo2_afiliado",
            "imagem": "",
            "categoria_id": "11042",
            "keyword_origem": "tênis masculino",
        },
    ]
