"""
src/storage/dashboard_sync.py
Salva dados para o painel dashboard local
"""

import json
import os
from pathlib import Path
from datetime import datetime

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

PRODUCTS_FILE = DATA_DIR / "produtos_coletados.json"
PUBLISHED_FILE = DATA_DIR / "vendas_publicadas.json"

def load_json_file(filepath, default=[]):
    if filepath.exists():
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return default
    return default

def save_json_file(filepath, data):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def save_products_to_dashboard(products):
    existing = load_json_file(PRODUCTS_FILE, [])
    
    existing_ids = {p.get("id") for p in existing if p.get("id")}
    
    for p in products:
        if p.get("id") not in existing_ids:
            p["coletado_em"] = datetime.now().isoformat()
            existing.append(p)
    
    save_json_file(PRODUCTS_FILE, existing)
    return len(existing)

def save_published_to_dashboard(products):
    published = load_json_file(PUBLISHED_FILE, [])
    
    for p in products:
        if p.get("status") == "publicado":
            published.append({
                "id": p.get("id", ""),
                "plataforma": p.get("plataforma", ""),
                "titulo": p.get("titulo", ""),
                "preco": p.get("preco_desconto", 0),
                "comissao": p.get("comissao", 0),
                "score": p.get("score", 0),
                "publicado_em": p.get("publicado_em", datetime.now().isoformat()),
            })
    
    save_json_file(PUBLISHED_FILE, published)
    return len(published)

def get_dashboard_stats():
    products = load_json_file(PRODUCTS_FILE, [])
    published = load_json_file(PUBLISHED_FILE, [])
    
    return {
        "total_coletados": len(products),
        "total_publicados": len(published),
        "shopee_coletados": len([p for p in products if p.get("plataforma") == "shopee"]),
        "amazon_coletados": len([p for p in products if p.get("plataforma") == "amazon"]),
        "ml_coletados": len([p for p in products if p.get("plataforma") == "mercadolivre"]),
    }