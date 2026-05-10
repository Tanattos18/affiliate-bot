"""
src/storage/sheets_sync.py
Sincronização com Google Sheets via gspread.

Configuração (gratuita):
1. Acesse: https://console.cloud.google.com
2. Crie projeto → Ative "Google Sheets API" e "Google Drive API"
3. Crie credencial "Conta de Serviço" → Baixe JSON
4. Abra sua planilha → Compartilhe com o e-mail da conta de serviço
5. Salve o JSON como credentials.json na raiz do projeto

Alternativa sem API (CSV manual):
Se não tiver credenciais, o módulo usa CSV local como fallback.
"""

import logging
import json
import csv
from pathlib import Path
from typing import List, Dict, Optional, Set
from datetime import datetime

logger = logging.getLogger(__name__)

# Fallback: caminho do CSV local
LOCAL_CSV_PATH = Path("data/products_cache.csv")

try:
    import gspread
    from google.oauth2.service_account import Credentials
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False
    logger.warning("[Sheets] gspread não disponível. Usando fallback CSV.")

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config


class SheetsSync:
    """
    Gerencia sincronização bidirecional com Google Sheets.
    Fallback automático para CSV local se Sheets não estiver disponível.
    """

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive.file",
    ]

    def __init__(self):
        self.client = None
        self.spreadsheet = None
        self._use_csv_fallback = False
        LOCAL_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> bool:
        """
        Conecta ao Google Sheets via conta de serviço.
        Retorna True se conectado, False se usando fallback CSV.
        """
        if not GSPREAD_AVAILABLE:
            logger.warning("[Sheets] gspread indisponível → modo CSV local")
            self._use_csv_fallback = True
            return False

        creds_file = Path(config.GOOGLE_CREDENTIALS_FILE)
        if not creds_file.exists():
            logger.warning(f"[Sheets] {creds_file} não encontrado → modo CSV local")
            self._use_csv_fallback = True
            return False

        if not config.GOOGLE_SHEET_ID:
            logger.warning("[Sheets] GOOGLE_SHEET_ID não configurado → modo CSV local")
            self._use_csv_fallback = True
            return False

        try:
            creds = Credentials.from_service_account_file(
                str(creds_file),
                scopes=self.SCOPES
            )
            self.client = gspread.authorize(creds)
            self.spreadsheet = self.client.open_by_key(config.GOOGLE_SHEET_ID)
            logger.info("[Sheets] ✅ Conectado ao Google Sheets com sucesso")
            self._ensure_sheets_structure()
            return True

        except Exception as e:
            logger.error(f"[Sheets] Falha na conexão: {e} → modo CSV local")
            self._use_csv_fallback = True
            return False

    def _ensure_sheets_structure(self):
        """Cria abas necessárias se não existirem."""
        if self._use_csv_fallback:
            return

        required_sheets = [
            (config.SHEET_PRODUCTS, config.SHEET_COLUMNS),
            (config.SHEET_PUBLISHED, config.SHEET_COLUMNS + ["score"]),
            (config.SHEET_LOGS, ["timestamp", "nivel", "mensagem", "modulo"]),
        ]

        existing = {ws.title for ws in self.spreadsheet.worksheets()}

        for sheet_name, headers in required_sheets:
            if sheet_name not in existing:
                ws = self.spreadsheet.add_worksheet(
                    title=sheet_name,
                    rows=1000,
                    cols=len(headers)
                )
                ws.append_row(headers)
                logger.info(f"[Sheets] Aba '{sheet_name}' criada com {len(headers)} colunas")

    def get_published_ids(self) -> Set[str]:
        """
        Retorna conjunto de IDs de produtos já publicados.
        Evita republicação duplicada.
        """
        if self._use_csv_fallback:
            return self._get_published_ids_csv()

        try:
            ws = self.spreadsheet.worksheet(config.SHEET_PUBLISHED)
            records = ws.get_all_records()
            ids = {str(r.get("id", "")) for r in records if r.get("id")}
            logger.debug(f"[Sheets] {len(ids)} IDs publicados recuperados")
            return ids
        except Exception as e:
            logger.error(f"[Sheets] Erro ao ler publicados: {e}")
            return set()

    def _get_published_ids_csv(self) -> Set[str]:
        """Fallback: lê IDs publicados do CSV local."""
        if not LOCAL_CSV_PATH.exists():
            return set()
        try:
            with open(LOCAL_CSV_PATH, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                return {row.get("id", "") for row in reader
                        if row.get("status") == "publicado"}
        except Exception as e:
            logger.error(f"[CSV] Erro ao ler cache: {e}")
            return set()

    def save_published(self, products: List[Dict]):
        """Salva produtos publicados no Google Sheets (ou CSV local)."""
        if not products:
            return

        if self._use_csv_fallback:
            self._save_published_csv(products)
            return

        try:
            ws = self.spreadsheet.worksheet(config.SHEET_PUBLISHED)
            rows_to_append = []

            for p in products:
                row = [
                    p.get("id", ""),
                    p.get("plataforma", ""),
                    p.get("titulo", "")[:120],
                    str(p.get("preco_original", 0)),
                    str(p.get("preco_desconto", 0)),
                    str(p.get("percentual_desconto", 0)),
                    str(p.get("comissao", 0)),
                    str(p.get("rating", 0)),
                    str(p.get("vendas", 0)),
                    p.get("url_original", ""),
                    p.get("url_afiliado", ""),
                    p.get("url_curta", ""),
                    p.get("status", "publicado"),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    p.get("publicado_em", datetime.now().isoformat()),
                    p.get("utm_source", "telegram"),
                    str(p.get("score", 0)),
                ]
                rows_to_append.append(row)

            if rows_to_append:
                ws.append_rows(rows_to_append, value_input_option="RAW")
                logger.info(f"[Sheets] {len(rows_to_append)} produtos salvos na aba 'Publicados'")

        except Exception as e:
            logger.error(f"[Sheets] Erro ao salvar publicados: {e}")
            self._save_published_csv(products)  # Fallback para CSV

    def _save_published_csv(self, products: List[Dict]):
        """Fallback: salva em CSV local."""
        file_exists = LOCAL_CSV_PATH.exists()
        with open(LOCAL_CSV_PATH, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=config.SHEET_COLUMNS + ["score"])
            if not file_exists:
                writer.writeheader()
            for p in products:
                writer.writerow({k: p.get(k, "") for k in config.SHEET_COLUMNS + ["score"]})
        logger.info(f"[CSV] {len(products)} produtos salvos em {LOCAL_CSV_PATH}")

    def log_event(self, level: str, message: str, module: str = "main"):
        """Registra evento na aba de logs do Google Sheets."""
        if self._use_csv_fallback:
            return  # Logs ficam apenas no arquivo local

        try:
            ws = self.spreadsheet.worksheet(config.SHEET_LOGS)
            ws.append_row([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                level.upper(),
                message[:500],
                module,
            ])
        except Exception as e:
            logger.debug(f"[Sheets] Erro ao registrar log: {e}")

    def get_pending_ml_products(self) -> List[Dict]:
        """
        Retorna produtos ML com status 'pendente' da planilha.
        Estes foram adicionados manualmente pelo operador.
        """
        if self._use_csv_fallback:
            logger.warning("[Sheets] Modo CSV: adicione produtos ML manualmente em data/ml_manual.csv")
            return []

        try:
            ws = self.spreadsheet.worksheet(config.SHEET_PRODUCTS)
            records = ws.get_all_records()
            pending = [
                r for r in records
                if r.get("plataforma") == "mercadolivre"
                and r.get("status", "").lower() == "pendente"
            ]
            logger.info(f"[Sheets] {len(pending)} produtos ML pendentes encontrados")
            return [self._normalize_sheet_record(r) for r in pending]
        except Exception as e:
            logger.error(f"[Sheets] Erro ao buscar produtos ML: {e}")
            return []

    def _normalize_sheet_record(self, record: dict) -> dict:
        """Normaliza registro do Sheets para o formato padrão do bot."""
        return {
            "id": str(record.get("id", "")),
            "plataforma": str(record.get("plataforma", "")),
            "titulo": str(record.get("titulo", "")),
            "preco_original": float(record.get("preco_original", 0) or 0),
            "preco_desconto": float(record.get("preco_desconto", 0) or 0),
            "percentual_desconto": int(record.get("percentual_desconto", 0) or 0),
            "comissao": float(record.get("comissao", 0) or 0),
            "rating": float(record.get("rating", 0) or 0),
            "vendas": int(record.get("vendas", 0) or 0),
            "url_original": str(record.get("url_original", "")),
            "url_afiliado": str(record.get("url_afiliado", "")),
            "url_curta": str(record.get("url_curta", "")),
            "status": "pendente",
        }


# ---- Funções standalone (compatibilidade com outros módulos) ----

def get_published_ids(sheets_client: SheetsSync) -> Set[str]:
    return sheets_client.get_published_ids()

def get_pending_ml_products(sheets_client: SheetsSync) -> List[Dict]:
    return sheets_client.get_pending_ml_products()
