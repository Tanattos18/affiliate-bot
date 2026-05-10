"""
src/publishers/telegram_bot.py
Publicação automatizada via Telegram Bot API.

Recursos implementados:
- Rate limiting (mínimo 60s entre mensagens, respeita limite de 30 msg/s do Telegram)
- Retry com backoff exponencial em caso de erro 429 (Too Many Requests)
- Modo dry-run (simula publicação sem enviar)
- Alertas de erro para o operador via DM no Telegram

Documentação: https://core.telegram.org/bots/api#sendmessage
"""

import time
import logging
import requests
from typing import Dict, Optional, List
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

logger = logging.getLogger(__name__)

# URL base da Telegram Bot API
TELEGRAM_API_BASE = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"


class TelegramPublisher:
    """
    Gerencia a publicação de mensagens em canais/grupos do Telegram.
    """

    def __init__(self, bot_token: str = None, channel_id: str = None):
        self.bot_token = bot_token or config.TELEGRAM_BOT_TOKEN
        self.channel_id = channel_id or config.TELEGRAM_CHANNEL_ID
        self.api_base = f"https://api.telegram.org/bot{self.bot_token}"
        self.last_send_time = 0.0
        self.messages_sent = 0
        self.errors = 0

    def _check_credentials(self) -> bool:
        """Verifica se o token do bot é válido."""
        if not self.bot_token or not self.channel_id:
            logger.error("Token do bot ou ID do canal não configurados!")
            return False
        return True

    @retry(
        stop=stop_after_attempt(config.TELEGRAM_MAX_RETRIES),
        wait=wait_exponential(multiplier=2, min=4, max=60),
        retry=retry_if_exception_type(requests.exceptions.RequestException)
    )
    def _send_raw(self, text: str, chat_id: str,
                  parse_mode: str = "MarkdownV2",
                  disable_web_page_preview: bool = False) -> dict:
        """
        Envio direto via Telegram Bot API com retry automático.
        Raises RequestException em caso de falha (ativa retry).
        """
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": disable_web_page_preview,
        }

        response = requests.post(
            f"{self.api_base}/sendMessage",
            json=payload,
            timeout=15
        )

        if response.status_code == 429:
            # Too Many Requests - Telegram informa tempo de espera
            retry_after = response.json().get("parameters", {}).get("retry_after", 30)
            logger.warning(f"[Telegram] Rate limit! Aguardando {retry_after}s...")
            time.sleep(retry_after)
            raise requests.exceptions.RequestException(f"Rate limit: retry after {retry_after}s")

        if response.status_code == 400:
            # Bad Request - geralmente erro de formatação Markdown
            error_desc = response.json().get("description", "")
            logger.error(f"[Telegram] Erro de formatação: {error_desc}")
            # Tenta reenviar sem Markdown
            if parse_mode == "MarkdownV2":
                logger.info("[Telegram] Tentando reenvio sem Markdown...")
                return self._send_raw(text, chat_id, parse_mode=None)
            raise ValueError(f"Mensagem inválida: {error_desc}")

        response.raise_for_status()
        return response.json()

    def _apply_rate_limit(self):
        """Garante espaçamento mínimo entre mensagens."""
        elapsed = time.time() - self.last_send_time
        wait_needed = config.TELEGRAM_RATE_LIMIT_SECONDS - elapsed
        if wait_needed > 0:
            logger.debug(f"[Telegram] Rate limiting: aguardando {wait_needed:.1f}s")
            time.sleep(wait_needed)

    def send_product(self, product: Dict) -> bool:
        """
        Publica um produto formatado no canal do Telegram.
        
        Args:
            product: Dicionário com dados do produto (inclui mensagem formatada).
        
        Returns:
            True se enviado com sucesso, False caso contrário.
        """
        if not self._check_credentials():
            return False

        # Importa formatter aqui para evitar circular import
        from src.processors.formatter import format_telegram_message, format_preview

        message = format_telegram_message(product)
        preview = format_preview(product)

        # Modo dry-run: apenas loga, não envia
        if config.DRY_RUN:
            logger.info(f"[DRY-RUN] Telegram → {preview}")
            logger.debug(f"[DRY-RUN] Mensagem:\n{message[:200]}...")
            self.messages_sent += 1
            return True

        try:
            self._apply_rate_limit()

            result = self._send_raw(
                text=message,
                chat_id=self.channel_id,
                parse_mode="MarkdownV2"
            )

            self.last_send_time = time.time()
            self.messages_sent += 1
            logger.info(f"[Telegram] ✅ Publicado: {preview}")
            return True

        except Exception as e:
            self.errors += 1
            logger.error(f"[Telegram] ❌ Falha ao publicar '{preview}': {e}")
            self.send_alert(f"❌ Erro ao publicar produto:\n`{preview[:100]}`\n\n`{str(e)[:200]}`")
            return False

    def send_products_batch(self, products: List[Dict]) -> Dict:
        """
        Publica uma lista de produtos com rate limiting entre cada um.
        
        Returns:
            Dicionário com estatísticas: {sucesso, falha, total}
        """
        results = {"sucesso": 0, "falha": 0, "total": len(products)}

        logger.info(f"[Telegram] Iniciando publicação de {len(products)} produtos...")

        for i, product in enumerate(products, 1):
            logger.info(f"[Telegram] Publicando {i}/{len(products)}: {product.get('id')}")
            success = self.send_product(product)

            if success:
                results["sucesso"] += 1
                product["publicado_em"] = datetime.now().isoformat()
                product["status"] = "publicado"
            else:
                results["falha"] += 1
                product["status"] = "erro"

        logger.info(
            f"[Telegram] Concluído: {results['sucesso']} publicados, "
            f"{results['falha']} falhas de {results['total']} total"
        )
        return results

    def send_text(self, text: str, chat_id: str = None) -> bool:
        """Envia texto simples (para alertas e notificações)."""
        if config.DRY_RUN:
            logger.info(f"[DRY-RUN] Telegram texto: {text[:100]}")
            return True

        try:
            self._send_raw(
                text=text,
                chat_id=chat_id or self.channel_id,
                parse_mode=None
            )
            return True
        except Exception as e:
            logger.error(f"[Telegram] Erro ao enviar texto: {e}")
            return False

    def send_alert(self, message: str, chat_id: str = None) -> bool:
        """
        Envia alerta de erro/aviso para o canal (ou DM do operador).
        Use chat_id do operador para alertas críticos privados.
        """
        if config.DRY_RUN:
            logger.warning(f"[DRY-RUN] ALERTA: {message[:100]}")
            return True

        try:
            self._send_raw(
                text=f"🤖 *Affiliate Bot Alert*\n\n{message}",
                chat_id=chat_id or self.channel_id,
                parse_mode="Markdown"
            )
            return True
        except Exception as e:
            logger.error(f"[Telegram] Falha ao enviar alerta: {e}")
            return False

    def test_connection(self) -> bool:
        """Testa conexão e permissões do bot."""
        try:
            response = requests.get(
                f"{self.api_base}/getMe",
                timeout=10
            )
            data = response.json()
            if data.get("ok"):
                bot_name = data["result"]["username"]
                logger.info(f"[Telegram] ✅ Bot conectado: @{bot_name}")
                return True
            else:
                logger.error(f"[Telegram] ❌ Falha na conexão: {data}")
                return False
        except Exception as e:
            logger.error(f"[Telegram] ❌ Erro de conexão: {e}")
            return False
