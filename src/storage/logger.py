"""
src/storage/logger.py
Configuração centralizada de logging com rotação de arquivos.
"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config


def setup_logger(name: str = "affiliate_bot") -> logging.Logger:
    """
    Configura e retorna o logger principal com:
    - Console: colorido, nível INFO
    - Arquivo: rotação por tamanho, nível DEBUG
    
    Args:
        name: Nome do logger.
    
    Returns:
        Logger configurado.
    """
    # Garante que o diretório de logs existe
    log_path = Path(config.LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Evita duplicação de handlers em recarregamentos
    if logger.handlers:
        return logger

    # ----- Handler de Console -----
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)

    # Usa colorlog se disponível
    try:
        import colorlog
        console_formatter = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s [%(levelname)s]%(reset)s %(name)s: %(message)s",
            datefmt="%H:%M:%S",
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "bold_red",
            }
        )
    except ImportError:
        console_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%H:%M:%S"
        )

    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # ----- Handler de Arquivo (com rotação) -----
    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_path),
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)-8s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    logger.info(
        f"Logger iniciado | arquivo: {config.LOG_FILE} | "
        f"DRY_RUN: {config.DRY_RUN}"
    )

    return logger


class BotLogger:
    """Helper para logging estruturado com contexto de execução."""

    def __init__(self, session_id: str = None):
        self.logger = setup_logger()
        self.session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.stats = {
            "produtos_buscados": 0,
            "produtos_filtrados": 0,
            "produtos_publicados": 0,
            "erros": 0,
            "inicio": datetime.now(),
        }

    def log_session_start(self):
        self.logger.info(
            f"{'=' * 50}\n"
            f"SESSÃO INICIADA: {self.session_id}\n"
            f"Modo: {'DRY-RUN (teste)' if config.DRY_RUN else 'PRODUÇÃO'}\n"
            f"{'=' * 50}"
        )

    def log_session_end(self):
        duration = (datetime.now() - self.stats["inicio"]).seconds
        self.logger.info(
            f"SESSÃO ENCERRADA: {self.session_id} | "
            f"Duração: {duration}s | "
            f"Buscados: {self.stats['produtos_buscados']} | "
            f"Publicados: {self.stats['produtos_publicados']} | "
            f"Erros: {self.stats['erros']}"
        )

    def update_stats(self, **kwargs):
        for k, v in kwargs.items():
            if k in self.stats:
                self.stats[k] += v
