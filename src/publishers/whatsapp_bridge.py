"""
src/publishers/whatsapp_bridge.py
Integração com WhatsApp - abordagem SEGURA e manual.

⚠️  AVISO IMPORTANTE SOBRE WHATSAPP:
    O WhatsApp Business API oficial tem custos e aprovação demorada.
    O uso de automação não-oficial (selenium, pywhatkit) viola os ToS do
    WhatsApp e pode resultar em BANIMENTO PERMANENTE DO NÚMERO.
    
    Este módulo implementa APENAS abordagens seguras:
    1. Geração de links wa.me/ para envio manual
    2. Salvamento de mensagens em arquivo para copiar e colar
    3. Notificações de lembrete para o operador via Telegram
    
    NÃO use este módulo para envio automatizado em massa.
"""

import logging
import urllib.parse
from typing import List, Dict
from datetime import datetime
from pathlib import Path

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config

logger = logging.getLogger(__name__)

# Diretório para salvar mensagens prontas
OUTPUT_DIR = Path("output/whatsapp")


class WhatsAppBridge:
    """
    Gerencia preparação de conteúdo para divulgação no WhatsApp.
    Estratégia: prepara mensagens prontas para o operador enviar manualmente.
    """

    def __init__(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    def generate_wame_link(self, phone: str, message: str) -> str:
        """
        Gera link wa.me/ para abrir conversa com mensagem pré-preenchida.
        O operador clica no link e o WhatsApp abre pronto para enviar.
        
        Args:
            phone: Número com DDI+DDD (ex: 5511999999999)
            message: Texto da mensagem.
        
        Returns:
            URL wa.me/ clicável.
        """
        encoded = urllib.parse.quote(message)
        return f"https://wa.me/{phone}?text={encoded}"

    def prepare_messages_file(self, products: List[Dict]) -> str:
        """
        Salva mensagens formatadas em arquivo TXT para copiar/colar no WhatsApp.
        
        Args:
            products: Lista de produtos processados.
        
        Returns:
            Caminho do arquivo gerado.
        """
        from src.processors.formatter import format_whatsapp_message

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = OUTPUT_DIR / f"whatsapp_messages_{timestamp}.txt"

        lines = [
            "=" * 60,
            f"MENSAGENS PARA WHATSAPP - {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            f"Total de ofertas: {len(products)}",
            "=" * 60,
            "",
            "INSTRUÇÕES:",
            "1. Copie cada mensagem abaixo",
            "2. Abra o WhatsApp Business",
            "3. Cole no grupo/lista de transmissão",
            "4. Aguarde 60-120 segundos entre cada envio",
            "",
            "=" * 60,
            "",
        ]

        for i, product in enumerate(products, 1):
            msg = format_whatsapp_message(product)
            lines += [
                f"--- OFERTA {i}/{len(products)} ---",
                msg,
                "",
                f"[Plataforma: {product.get('plataforma', '?')} | "
                f"ID: {product.get('id', '?')} | "
                f"Score: {product.get('score', 0):.1f}]",
                "",
                "=" * 60,
                "",
            ]

        content = "\n".join(lines)

        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"[WhatsApp] {len(products)} mensagens salvas em: {filename}")
        return str(filename)

    def generate_wa_links_batch(self, products: List[Dict],
                                 phone: str = None) -> List[str]:
        """
        Gera lista de links wa.me/ para abertura rápida no celular.
        
        Args:
            products: Lista de produtos.
            phone: Número destino (opcional; sem número abre contato vazio).
        
        Returns:
            Lista de URLs wa.me/.
        """
        from src.processors.formatter import format_whatsapp_message

        phone = phone or config.WHATSAPP_PHONE or ""
        links = []

        for product in products:
            msg = format_whatsapp_message(product)
            link = self.generate_wame_link(phone, msg)
            links.append(link)

        return links

    def notify_operator_via_telegram(self, products: List[Dict],
                                      telegram_publisher) -> bool:
        """
        Notifica o operador no Telegram que mensagens WhatsApp estão prontas.
        Inclui resumo das ofertas e instrução de ação.
        
        Esta é a abordagem RECOMENDADA para WhatsApp:
        Telegram avisa → operador abre arquivo → cola manualmente no WA
        """
        if not products:
            return False

        summary_lines = [
            f"📱 *{len(products)} oferta(s) prontas para WhatsApp!*",
            "",
            "Resumo das ofertas:",
        ]

        for i, p in enumerate(products[:5], 1):  # Máximo 5 no resumo
            price = p.get("preco_desconto") or p.get("preco_original", 0)
            platform = p.get("plataforma", "?").capitalize()
            title = p.get("titulo", "?")[:40]
            summary_lines.append(f"{i}. [{platform}] {title}... R${price:.2f}")

        if len(products) > 5:
            summary_lines.append(f"... e mais {len(products) - 5} ofertas")

        summary_lines += [
            "",
            "📂 Arquivo salvo em: `output/whatsapp/`",
            "👆 Abra o arquivo e envie as mensagens manualmente",
            "",
            "⚠️ _Lembre-se: espere 60-120s entre cada envio no WA_",
        ]

        message = "\n".join(summary_lines)

        if hasattr(telegram_publisher, 'send_alert'):
            return telegram_publisher.send_alert(message)

        return False

    def check_pywhatkit_availability(self) -> bool:
        """
        Verifica se pywhatkit está disponível.
        
        ⚠️  AVISO: pywhatkit usa selenium + WhatsApp Web.
            Risco de banimento. Use APENAS para testes locais
            com seu próprio número. NUNCA em produção massiva.
        """
        try:
            import pywhatkit
            logger.warning(
                "[WhatsApp] pywhatkit disponível. "
                "ATENÇÃO: use com cautela - risco de banimento!"
            )
            return True
        except ImportError:
            return False
