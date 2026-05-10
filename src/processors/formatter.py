"""
src/processors/formatter.py
Formata produtos em mensagens prontas para publicação.

Suporta Markdown do Telegram (MarkdownV2) e texto simples para WhatsApp.
"""

import re
import logging
from typing import Dict, Optional

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

logger = logging.getLogger(__name__)

# Emojis por plataforma
PLATFORM_EMOJI = {
    "shopee": "🛍️",
    "amazon": "📦",
    "mercadolivre": "🛒",
}

# Emojis de contexto por palavras-chave no título
TITLE_KEYWORDS_EMOJI = {
    ("fone", "headphone", "earphone", "auricular"): "🎧",
    ("tênis", "sapato", "calçado", "sneaker"): "👟",
    ("notebook", "laptop", "computador"): "💻",
    ("celular", "smartphone", "iphone", "samsung"): "📱",
    ("smartwatch", "relógio", "watch"): "⌚",
    ("câmera", "camera", "fotografica"): "📷",
    ("livro", "kindle"): "📚",
    ("perfume", "cosmético", "skincare", "beleza"): "💄",
    ("air fryer", "panela", "cozinha", "fritadeira"): "🍳",
    ("mochila", "bolsa", "bag"): "🎒",
    ("carregador", "powerbank", "bateria"): "🔋",
    ("mouse", "teclado", "keyboard", "gamer"): "🖱️",
}


def _get_emoji(product: Dict) -> str:
    """Determina emoji contextual baseado no título do produto."""
    title_lower = product.get("titulo", "").lower()
    for keywords, emoji in TITLE_KEYWORDS_EMOJI.items():
        if any(k in title_lower for k in keywords):
            return emoji
    return PLATFORM_EMOJI.get(product.get("plataforma", ""), "🛒")


def _escape_markdown_v2(text: str) -> str:
    """
    Escapa caracteres especiais para o MarkdownV2 do Telegram.
    Caracteres que precisam de escape: _ * [ ] ( ) ~ ` > # + - = | { } . !
    """
    special_chars = r'\_*[]()~`>#+-=|{}.!'
    return re.sub(r'([' + re.escape(special_chars) + r'])', r'\\\1', str(text))


def format_telegram_message(product: Dict) -> str:
    """
    Formata uma mensagem Markdown para o Telegram.
    Usa MarkdownV2 (padrão atual do Telegram Bot API).
    
    Args:
        product: Dicionário com dados do produto.
    
    Returns:
        String formatada em MarkdownV2.
    """
    emoji = _get_emoji(product)
    platform = product.get("plataforma", "").upper()
    platform_emoji = PLATFORM_EMOJI.get(product.get("plataforma", ""), "🛒")
    hashtags = config.HASHTAGS.get(product.get("plataforma", ""), "#Oferta")

    title = _escape_markdown_v2(product.get("titulo", "Produto sem nome"))
    url = product.get("url_curta") or product.get("url_afiliado", "")
    
    preco_desc = product.get("preco_desconto") or product.get("preco_original", 0)
    preco_orig = product.get("preco_original", 0)
    desconto_pct = product.get("percentual_desconto", 0)
    rating = product.get("rating", 0)
    score = product.get("score", 0)

    # Linha de preço
    if desconto_pct > 0 and preco_orig > preco_desc:
        preco_str = (
            f"~R\\$ {preco_orig:.2f}~ → "
            f"*R\\$ {preco_desc:.2f}* "
            f"\\(\\-{desconto_pct}%\\)"
        )
    else:
        preco_str = f"*R\\$ {preco_desc:.2f}*"

    # Rating
    stars = "⭐" * int(rating) if rating >= 1 else ""
    rating_str = f"{stars} {rating:.1f}" if rating > 0 else ""

    # Monta mensagem
    lines = [
        f"{emoji} *{title}*",
        f"",
        f"💰 {preco_str}",
    ]

    if rating_str:
        lines.append(f"⭐ Avaliação: {_escape_markdown_v2(str(rating))}/5")

    lines += [
        f"",
        f"🔗 [Ver oferta \\→]({url})",
        f"",
        f"{platform_emoji} _{platform_emoji} {_escape_markdown_v2(platform)}_",
        f"{_escape_markdown_v2(hashtags)}",
        f"",
        f"⚠️ _Link de afiliado \\- preços podem mudar_",
    ]

    return "\n".join(lines)


def format_whatsapp_message(product: Dict) -> str:
    """
    Formata mensagem para WhatsApp (texto simples, sem MarkdownV2).
    WhatsApp usa: *negrito*, _itálico_, ~tachado~.
    """
    emoji = _get_emoji(product)
    hashtags = config.HASHTAGS.get(product.get("plataforma", ""), "#Oferta")
    platform = product.get("plataforma", "").upper()
    platform_emoji = PLATFORM_EMOJI.get(product.get("plataforma", ""), "🛒")

    title = product.get("titulo", "Produto sem nome")
    url = product.get("url_curta") or product.get("url_afiliado", "")
    preco_desc = product.get("preco_desconto") or product.get("preco_original", 0)
    preco_orig = product.get("preco_original", 0)
    desconto_pct = product.get("percentual_desconto", 0)
    rating = product.get("rating", 0)

    # Linha de preço
    if desconto_pct > 0 and preco_orig > preco_desc:
        preco_str = f"~R$ {preco_orig:.2f}~ por *R$ {preco_desc:.2f}* (-{desconto_pct}%)"
    else:
        preco_str = f"*R$ {preco_desc:.2f}*"

    msg = (
        f"{emoji} *{title}*\n\n"
        f"💰 {preco_str}\n"
    )

    if rating > 0:
        msg += f"⭐ {rating:.1f}/5\n"

    msg += (
        f"\n🔗 {url}\n\n"
        f"{platform_emoji} {platform}\n"
        f"{hashtags}\n\n"
        f"⚠️ _Link de afiliado - preços podem mudar_"
    )

    return msg


def format_preview(product: Dict) -> str:
    """Versão simplificada para log e dry-run."""
    return (
        f"[{product.get('plataforma', '?').upper()}] "
        f"{product.get('titulo', '?')[:60]}... "
        f"| R${product.get('preco_desconto', 0):.2f} "
        f"| Score: {product.get('score', 0):.1f}"
    )
