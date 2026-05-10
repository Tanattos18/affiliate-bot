"""
src/processors/link_generator.py
Geração e encurtamento de links de afiliado com UTM tracking.

Usa bit.ly (plano gratuito: 1000 links/mês) ou pyshorteners
como fallback. UTM params permitem rastrear cliques no Google Analytics.
"""

import logging
import requests
from urllib.parse import urlparse, urlencode, urlunparse, parse_qs, urljoin
from typing import Optional

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

logger = logging.getLogger(__name__)

# UTM padrão para rastreamento
UTM_DEFAULTS = {
    "utm_source": "telegram",
    "utm_medium": "affiliate_bot",
    "utm_campaign": "ofertas_diarias",
}


def add_utm_params(url: str, platform: str, product_id: str) -> str:
    """
    Adiciona parâmetros UTM à URL para rastreamento de cliques.
    
    Args:
        url: URL original do produto.
        platform: Plataforma (shopee, amazon, mercadolivre).
        product_id: ID do produto para utm_content.
    
    Returns:
        URL com parâmetros UTM adicionados.
    """
    parsed = urlparse(url)
    
    # Preserva query params existentes e adiciona UTMs
    params = {
        **UTM_DEFAULTS,
        "utm_source": "telegram",
        "utm_campaign": f"oferta_{platform}",
        "utm_content": product_id[:50],
    }
    
    # Concatena com params existentes
    existing = parsed.query
    utm_string = urlencode(params)
    new_query = f"{existing}&{utm_string}" if existing else utm_string
    
    return urlunparse(parsed._replace(query=new_query))


def shorten_with_bitly(url: str) -> Optional[str]:
    """
    Encurta URL usando a API do bit.ly (plano gratuito).
    Limite: 1000 encurtamentos/mês no plano grátis.
    
    Args:
        url: URL longa a encurtar.
    
    Returns:
        URL encurtada ou None em caso de erro.
    """
    if not config.BITLY_TOKEN:
        logger.debug("Token bit.ly não configurado, pulando encurtamento")
        return None

    headers = {
        "Authorization": f"Bearer {config.BITLY_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {"long_url": url}

    try:
        response = requests.post(
            "https://api-ssl.bitly.com/v4/shorten",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            short_url = response.json().get("link", "")
            logger.debug(f"bit.ly: {url[:50]}... → {short_url}")
            return short_url
        elif response.status_code == 429:
            logger.warning("bit.ly: Rate limit atingido. Usando URL original.")
            return None
        elif response.status_code == 422:
            logger.warning(f"bit.ly: URL inválida para encurtamento: {url[:50]}")
            return None
        else:
            logger.error(f"bit.ly: Erro {response.status_code}: {response.text[:100]}")
            return None

    except requests.exceptions.Timeout:
        logger.warning("bit.ly: Timeout na requisição")
        return None
    except Exception as e:
        logger.exception(f"bit.ly: Erro inesperado: {e}")
        return None


def shorten_with_tinyurl(url: str) -> Optional[str]:
    """
    Fallback: Encurta URL usando TinyURL (sem autenticação, gratuito).
    Menos confiável que bit.ly mas sem limites de uso.
    """
    try:
        response = requests.get(
            f"https://tinyurl.com/api-create.php?url={url}",
            timeout=10
        )
        if response.status_code == 200 and response.text.startswith("http"):
            return response.text.strip()
    except Exception as e:
        logger.warning(f"TinyURL: Erro: {e}")
    return None


def generate_tracking_link(url: str, platform: str, product_id: str) -> str:
    """
    Pipeline completo de geração de link rastreável.
    
    1. Adiciona UTM params
    2. Tenta bit.ly
    3. Fallback para TinyURL
    4. Fallback final para URL com UTM
    
    Args:
        url: URL de afiliado original.
        platform: Plataforma de origem.
        product_id: ID do produto.
    
    Returns:
        URL final (encurtada com rastreamento ou UTM sem encurtamento).
    """
    # Passo 1: Adiciona UTMs
    url_with_utm = add_utm_params(url, platform, product_id)
    
    # Passo 2: Tenta bit.ly
    short_url = shorten_with_bitly(url_with_utm)
    if short_url:
        return short_url
    
    # Passo 3: Fallback TinyURL
    short_url = shorten_with_tinyurl(url_with_utm)
    if short_url:
        return short_url
    
    # Passo 4: URL com UTM (sem encurtamento)
    logger.info(f"Usando URL com UTM sem encurtamento para {product_id}")
    return url_with_utm


def enrich_products_with_links(products: list) -> list:
    """
    Enriquece lista de produtos com links rastreáveis encurtados.
    Modifica in-place e retorna a lista atualizada.
    """
    for p in products:
        url = p.get("url_afiliado") or p.get("url_original", "")
        if not url:
            continue
        
        p["url_curta"] = generate_tracking_link(
            url,
            platform=p.get("plataforma", "unknown"),
            product_id=p.get("id", "")
        )
    
    return products
