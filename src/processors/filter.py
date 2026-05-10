"""
src/processors/filter.py
Filtragem, deduplicação e scoring de produtos.

O sistema de scoring prioriza produtos com:
- Alta comissão (maior impacto no lucro)
- Bom rating (credibilidade)
- Alto volume de vendas (prova social)
- Desconto expressivo (apelo ao consumidor)
"""

import logging
import hashlib
from typing import List, Dict, Set
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Pesos do scoring (soma = 1.0)
WEIGHT_COMMISSION = 0.35
WEIGHT_RATING = 0.25
WEIGHT_SALES = 0.20
WEIGHT_DISCOUNT = 0.20


def deduplicate(products: List[Dict], published_ids: Set[str]) -> List[Dict]:
    """
    Remove produtos duplicados e já publicados.
    
    Args:
        products: Lista de produtos coletados.
        published_ids: IDs de produtos já publicados (do Google Sheets).
    
    Returns:
        Lista sem duplicatas e sem já publicados.
    """
    seen_ids = set()
    unique_products = []

    for p in products:
        pid = p.get("id", "")
        if not pid:
            # Gera ID por hash da URL se não houver ID
            url = p.get("url_afiliado", p.get("url_original", ""))
            pid = "hash_" + hashlib.md5(url.encode()).hexdigest()[:12]
            p["id"] = pid

        # Remove se já visto nesta rodada ou já publicado anteriormente
        if pid in seen_ids:
            continue
        if pid in published_ids:
            logger.debug(f"Produto já publicado, ignorando: {pid}")
            continue

        seen_ids.add(pid)
        unique_products.append(p)

    logger.info(f"Deduplicação: {len(products)} → {len(unique_products)} produtos únicos")
    return unique_products


def calculate_score(product: Dict) -> float:
    """
    Calcula score de 0 a 100 para priorização de publicação.
    
    Normaliza cada dimensão para [0, 1] e aplica pesos.
    """
    # Normaliza comissão (0-20% → 0-1)
    commission_raw = min(product.get("comissao", 0), 20.0)
    commission_score = commission_raw / 20.0

    # Normaliza rating (0-5 → 0-1)
    rating_raw = min(product.get("rating", 0), 5.0)
    rating_score = rating_raw / 5.0

    # Normaliza vendas (0-50000+ → 0-1, com log para suavizar)
    import math
    sales_raw = max(product.get("vendas", 0), 1)
    sales_score = min(math.log10(sales_raw) / math.log10(50000), 1.0)

    # Normaliza desconto (0-80% → 0-1)
    discount_raw = min(product.get("percentual_desconto", 0), 80.0)
    discount_score = discount_raw / 80.0

    # Score final ponderado
    score = (
        commission_score * WEIGHT_COMMISSION +
        rating_score * WEIGHT_RATING +
        sales_score * WEIGHT_SALES +
        discount_score * WEIGHT_DISCOUNT
    ) * 100

    return round(score, 2)


def filter_and_rank(products: List[Dict],
                    min_price: float = 20.0,
                    max_price: float = 5000.0,
                    top_n: int = 10) -> List[Dict]:
    """
    Aplica filtros finais e ordena por score.
    
    Args:
        products: Lista de produtos deduplicados.
        min_price: Preço mínimo (evita produtos muito baratos/irrelevantes).
        max_price: Preço máximo (evita produtos inacessíveis).
        top_n: Quantidade máxima de produtos a retornar.
    
    Returns:
        Lista filtrada e ordenada por score decrescente.
    """
    filtered = []

    for p in products:
        price = p.get("preco_desconto") or p.get("preco_original", 0)

        # Filtra por faixa de preço
        if price < min_price or price > max_price:
            logger.debug(f"Produto fora da faixa de preço (R${price:.2f}): {p['id']}")
            continue

        # Filtra produtos sem título ou URL
        if not p.get("titulo") or not p.get("url_afiliado"):
            logger.debug(f"Produto sem título/URL: {p['id']}")
            continue

        # Calcula e armazena score
        p["score"] = calculate_score(p)
        filtered.append(p)

    # Ordena por score decrescente
    ranked = sorted(filtered, key=lambda x: x["score"], reverse=True)

    logger.info(f"Filtragem: {len(products)} → {len(filtered)} aprovados, "
                f"retornando top {min(top_n, len(ranked))}")

    return ranked[:top_n]


def get_published_ids_from_sheets(sheets_client=None) -> Set[str]:
    """
    Recupera IDs de produtos já publicados do Google Sheets.
    Evita republicação duplicada.
    """
    if sheets_client is None:
        return set()

    try:
        from src.storage.sheets_sync import get_published_ids
        return get_published_ids(sheets_client)
    except Exception as e:
        logger.exception(f"Erro ao recuperar IDs publicados: {e}")
        return set()
