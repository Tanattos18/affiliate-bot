"""
src/fetchers/ml_manual.py
Módulo de curadoria manual para Mercado Livre.

⚠️  ATENÇÃO: O Mercado Livre NÃO possui API pública de afiliados.
    O programa oficial é: https://afiliados.mercadolivre.com.br
    
    Fluxo correto:
    1. Acesse o painel de afiliados do ML
    2. Gere links de afiliado para produtos manualmente
    3. Salve na aba "Produtos" do Google Sheets
    4. Este módulo lê a planilha e prepara os dados para publicação

    ❌ NÃO use scraping automatizado no ML. Isso viola os ToS e pode
       resultar em bloqueio de IP e encerramento da conta de afiliado.
"""

import logging
from typing import List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


def fetch_ml_from_sheets(sheets_client=None) -> List[Dict]:
    """
    Lê produtos do Mercado Livre já curados manualmente no Google Sheets.
    
    Formato esperado na planilha (aba 'Produtos', plataforma='mercadolivre'):
    - id: identificador único (ex: ml_001)
    - titulo: nome do produto
    - preco_original: preço sem desconto
    - preco_desconto: preço com desconto
    - url_afiliado: link de afiliado gerado no painel ML
    - status: 'pendente' (será publicado) ou 'publicado'

    Returns:
        Lista de produtos pendentes normalizados.
    """
    if sheets_client is None:
        logger.warning("[ML] Nenhum client de Sheets fornecido. Retornando lista vazia.")
        return []

    try:
        # Importação aqui para evitar dependência circular
        from src.storage.sheets_sync import get_pending_ml_products
        products = get_pending_ml_products(sheets_client)
        logger.info(f"[ML] {len(products)} produtos pendentes encontrados na planilha")
        return products
    except Exception as e:
        logger.exception(f"[ML] Erro ao ler planilha: {e}")
        return []


def generate_ml_whatsapp_links(products: List[Dict]) -> List[str]:
    """
    Gera links formatados para envio manual via WhatsApp.
    Retorna lista de textos prontos para copiar e colar.
    """
    messages = []
    for p in products:
        desconto = ""
        if p.get("percentual_desconto", 0) > 0:
            desconto = f" ({p['percentual_desconto']}% OFF)"

        msg = (
            f"🔥 *{p['titulo']}*\n"
            f"💰 De R$ {p['preco_original']:.2f} "
            f"por *R$ {p['preco_desconto']:.2f}*{desconto}\n"
            f"🔗 {p.get('url_curta') or p.get('url_afiliado', '')}\n"
            f"#MercadoLivre #Oferta #Promoção"
        )
        messages.append(msg)
    return messages


# ---- TEMPLATE PARA PLANILHA ----
ML_SHEET_TEMPLATE = {
    "headers": [
        "id", "plataforma", "titulo", "preco_original", "preco_desconto",
        "percentual_desconto", "comissao", "rating", "url_afiliado",
        "status", "data_adicao", "observacao"
    ],
    "example_row": [
        "ml_001", "mercadolivre", "Produto Exemplo ML",
        "199.90", "149.90", "25", "7.5", "4.5",
        "https://mercadolivre.com.br/mlb-XXXXXXX?afiliado=SEU_ID",
        "pendente", datetime.now().strftime("%Y-%m-%d"), "Produto manual"
    ]
}


def print_ml_setup_instructions():
    """Imprime instruções de configuração do ML no terminal."""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║         CONFIGURAÇÃO - MERCADO LIVRE AFILIADOS          ║
    ╠══════════════════════════════════════════════════════════╣
    ║                                                          ║
    ║  1. Acesse: https://afiliados.mercadolivre.com.br       ║
    ║  2. Cadastre-se no programa de afiliados                 ║
    ║  3. Encontre produtos com boa comissão                   ║
    ║  4. Gere o link de afiliado no painel                    ║
    ║  5. Adicione na planilha Google Sheets:                  ║
    ║     - Aba: Produtos                                      ║
    ║     - Coluna 'plataforma': mercadolivre                  ║
    ║     - Coluna 'status': pendente                          ║
    ║  6. O bot irá publicar automaticamente!                  ║
    ║                                                          ║
    ║  ⚠️  Comissão ML: varia de 7% a 12% por categoria       ║
    ║  ⚠️  Prazo de cookie: 30 dias após o clique              ║
    ╚══════════════════════════════════════════════════════════╝
    """)
