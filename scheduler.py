"""
scheduler.py - Loop principal e agendamento do Affiliate Bot

Orquestra todo o fluxo:
1. Busca de produtos (Shopee, Amazon, Mercado Livre)
2. Processamento (deduplicação, scoring, geração de links)
3. Publicação (Telegram, preparação para WhatsApp)
4. Sincronização (Google Sheets, logs)

Execução:
  python scheduler.py             → Modo agendado (produção/teste)
  python scheduler.py --once      → Executa uma vez e sai
  python scheduler.py --dry-run   → Modo teste forçado
"""

import sys
import time
import logging
import argparse
from datetime import datetime

# Configura path antes de importações locais
sys.path.insert(0, ".")

# Importa logger primeiro (outros módulos dependem dele)
from src.storage.logger import setup_logger, BotLogger
logger = setup_logger("scheduler")

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from src.fetchers.shopee_api import fetch_shopee_products, fetch_shopee_demo
from src.fetchers.amazon_api import fetch_amazon_products, fetch_amazon_demo
from src.fetchers.ml_manual import fetch_ml_from_sheets
from src.processors.filter import deduplicate, filter_and_rank, get_published_ids_from_sheets
from src.processors.link_generator import enrich_products_with_links
from src.publishers.telegram_bot import TelegramPublisher
from src.publishers.whatsapp_bridge import WhatsAppBridge
from src.storage.sheets_sync import SheetsSync
from src.storage.dashboard_sync import save_products_to_dashboard, save_published_to_dashboard


def run_pipeline(bot_logger: BotLogger = None):
    """
    Pipeline principal de coleta → processamento → publicação.
    Executado a cada ciclo agendado.
    """
    session = bot_logger or BotLogger()
    session.log_session_start()
    logger.info(f"🚀 Iniciando pipeline | DRY_RUN: {config.DRY_RUN}")

    # =========================================================
    # PASSO 1: Inicializar conexões
    # =========================================================
    sheets = SheetsSync()
    sheets_connected = sheets.connect()
    if not sheets_connected:
        logger.warning("Google Sheets indisponível. Usando modo CSV local.")

    telegram = TelegramPublisher()
    if not config.DRY_RUN:
        if not telegram.test_connection():
            logger.critical("❌ Telegram não conectado. Abortando pipeline.")
            return

    whatsapp = WhatsAppBridge()

    # =========================================================
    # PASSO 2: Buscar produtos de todas as fontes
    # =========================================================
    all_products = []

    logger.info("📡 Fase 1: Buscando produtos...")

    # Shopee
    if config.SHOPEE_APP_ID:
        shopee_products = fetch_shopee_products()
    else:
        logger.info("[Shopee] Sem credenciais → usando dados demo")
        shopee_products = fetch_shopee_demo()

    all_products.extend(shopee_products)
    logger.info(f"[Shopee] {len(shopee_products)} produtos coletados")

    # Amazon
    if config.AMAZON_ACCESS_KEY:
        amazon_products = fetch_amazon_products()
    else:
        logger.info("[Amazon] Sem credenciais → usando dados demo")
        amazon_products = fetch_amazon_demo()

    all_products.extend(amazon_products)
    logger.info(f"[Amazon] {len(amazon_products)} produtos coletados")

    # Mercado Livre (manual via Sheets)
    ml_products = fetch_ml_from_sheets(sheets if sheets_connected else None)
    all_products.extend(ml_products)
    logger.info(f"[ML] {len(ml_products)} produtos do Sheets")

    session.update_stats(produtos_buscados=len(all_products))
    logger.info(f"📦 Total coletado: {len(all_products)} produtos")

    if not all_products:
        logger.warning("⚠️ Nenhum produto coletado. Encerrando pipeline.")
        session.log_session_end()
        return

    # =========================================================
    # PASSO 3: Processar e filtrar
    # =========================================================
    logger.info("⚙️ Fase 2: Processando produtos...")

    # Recupera IDs já publicados (evita duplicatas)
    published_ids = get_published_ids_from_sheets(sheets if sheets_connected else None)
    logger.info(f"IDs já publicados: {len(published_ids)}")

    # Deduplicação
    unique_products = deduplicate(all_products, published_ids)

    # Filtragem e ranking por score
    top_products = filter_and_rank(
        unique_products,
        min_price=20.0,
        max_price=5000.0,
        top_n=10  # Máximo de produtos por ciclo
    )

    session.update_stats(produtos_filtrados=len(top_products))
    logger.info(f"✅ {len(top_products)} produtos aprovados para publicação")

    if not top_products:
        logger.info("Nenhum produto novo para publicar neste ciclo.")
        session.log_session_end()
        return

    # Enriquece com links rastreáveis
    logger.info("🔗 Gerando links de rastreamento...")
    enriched_products = enrich_products_with_links(top_products)

    # =========================================================
    # PASSO 4: Publicar no Telegram
    # =========================================================
    logger.info(f"📢 Fase 3: Publicando {len(enriched_products)} produtos no Telegram...")

    # Publica em lotes respeitando rate limit
    # Máximo 5 produtos por ciclo (personalize conforme necessidade)
    products_to_publish = enriched_products[:5]
    results = telegram.send_products_batch(products_to_publish)

    published_products = [p for p in products_to_publish if p.get("status") == "publicado"]
    session.update_stats(produtos_publicados=len(published_products))

    logger.info(
        f"📊 Telegram: {results['sucesso']} sucesso, "
        f"{results['falha']} falhas de {results['total']}"
    )

    # =========================================================
    # PASSO 5: Preparar WhatsApp
    # =========================================================
    if enriched_products:
        logger.info("📱 Fase 4: Preparando mensagens WhatsApp...")
        wa_file = whatsapp.prepare_messages_file(enriched_products)

        # Notifica operador via Telegram
        whatsapp.notify_operator_via_telegram(enriched_products, telegram)

    # =========================================================
    # PASSO 6: Salvar no Google Sheets
    # =========================================================
    logger.info("💾 Fase 5: Sincronizando com Google Sheets...")

    if published_products:
        sheets.save_published(published_products)
        save_published_to_dashboard(published_products)
        sheets.log_event(
            "INFO",
            f"Pipeline concluído: {len(published_products)} publicados",
            "scheduler"
        )

    save_products_to_dashboard(all_products)

    # =========================================================
    # FINALIZAÇÃO
    # =========================================================
    session.log_session_end()

    next_run_msg = "Próxima execução conforme agendamento."
    if config.DRY_RUN:
        next_run_msg = "[DRY-RUN] Nenhum dado foi publicado de verdade."

    logger.info(f"✅ Pipeline encerrado. {next_run_msg}")


def main():
    """Ponto de entrada: parse de argumentos e modo de execução."""
    parser = argparse.ArgumentParser(
        description="Affiliate Bot - Automação de vendas por afiliação"
    )
    parser.add_argument("--once", action="store_true",
                        help="Executa o pipeline uma vez e sai")
    parser.add_argument("--dry-run", action="store_true",
                        help="Força modo teste (não publica)")
    args = parser.parse_args()

    # Força dry-run via argumento
    if args.dry_run:
        config.DRY_RUN = True
        logger.info("⚠️ Modo DRY-RUN forçado via argumento")

    if args.once:
        # Executa uma vez e sai
        logger.info("Modo --once: executando pipeline uma única vez...")
        run_pipeline()
        return

    # ---- Modo agendado ----
    logger.info("📅 Iniciando modo agendado...")
    logger.info(f"Horários configurados: {config.SCHEDULE_TIMES}")

    scheduler = BlockingScheduler(timezone="America/Sao_Paulo")

    # Adiciona jobs para cada horário de pico
    for time_str in config.SCHEDULE_TIMES:
        hour, minute = map(int, time_str.split(":"))
        scheduler.add_job(
            run_pipeline,
            trigger=CronTrigger(hour=hour, minute=minute),
            id=f"pipeline_{time_str.replace(':', '')}",
            name=f"Pipeline {time_str}",
            max_instances=1,       # Evita execuções paralelas
            misfire_grace_time=300  # Tolera até 5 min de atraso
        )
        logger.info(f"Job agendado: {time_str}")

    logger.info(
        f"\n{'=' * 50}\n"
        f"🤖 Affiliate Bot ATIVO\n"
        f"Modo: {'DRY-RUN' if config.DRY_RUN else 'PRODUÇÃO'}\n"
        f"Horários: {', '.join(config.SCHEDULE_TIMES)}\n"
        f"Pressione Ctrl+C para encerrar\n"
        f"{'=' * 50}\n"
    )

    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("⏹️ Bot encerrado pelo operador.")
        scheduler.shutdown()


if __name__ == "__main__":
    main()
