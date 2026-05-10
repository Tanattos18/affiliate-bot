"""
dashboard.py - Painel local para acompanhar o Affiliate Bot

Executar: python dashboard.py
Acessar: http://localhost:5000
"""

import os
import json
import csv
import logging
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template_string, jsonify, request

app = Flask(__name__)

DATA_DIR = Path("data")
OUTPUT_DIR = Path("output/whatsapp")
LOGS_DIR = Path("logs")

DATA_DIR.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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

def get_products_by_platform():
    products = load_json_file(PRODUCTS_FILE, [])
    platforms = {"shopee": [], "amazon": [], "mercadolivre": []}
    
    for p in products:
        platform = p.get("plataforma", "").lower()
        if platform in platforms:
            platforms[platform].append(p)
    
    return platforms

def get_published_stats():
    published = load_json_file(PUBLISHED_FILE, [])

    stats = {
        "total_vendas": len(published),
        "por_plataforma": {"shopee": 0, "amazon": 0, "mercadolivre": 0},
        "ultima_publicacao": None,
        "vendas_hoje": 0,
        "vendas_semana": 0,
    }

    today = datetime.now().strftime("%Y-%m-%d")
    week_ago = datetime.now().timestamp() - (7 * 24 * 60 * 60)

    for p in published:
        platform = p.get("plataforma", "").lower()
        if platform in stats["por_plataforma"]:
            stats["por_plataforma"][platform] += 1

        publicado_em = p.get("publicado_em", "")
        if publicado_em:
            if today in publicado_em:
                stats["vendas_hoje"] += 1

            try:
                pub_date = datetime.fromisoformat(publicado_em.replace("Z", "+00:00"))
                if pub_date.timestamp() > week_ago:
                    stats["vendas_semana"] += 1
            except:
                pass

    if published:
        stats["ultima_publicacao"] = published[-1].get("publicado_em", "")

    return stats

def get_products_by_date(date_str):
    products = load_json_file(PRODUCTS_FILE, [])
    published = load_json_file(PUBLISHED_FILE, [])

    collected = []
    published_list = []

    for p in products:
        coletado_em = p.get("coletado_em", "")
        if date_str in coletado_em:
            collected.append(p)

    for p in published:
        publicado_em = p.get("publicado_em", "")
        if date_str in publicado_em:
            published_list.append(p)

    return {
        "coletados": collected,
        "publicados": published_list,
        "total_coletados": len(collected),
        "total_publicados": len(published_list)
    }

def get_calendar_data():
    products = load_json_file(PRODUCTS_FILE, [])
    published = load_json_file(PUBLISHED_FILE, [])

    calendar = {}

    for p in products:
        coletado_em = p.get("coletado_em", "")
        if coletado_em:
            date = coletado_em[:10]
            if date not in calendar:
                calendar[date] = {"coletados": 0, "publicados": 0}
            calendar[date]["coletados"] += 1

    for p in published:
        publicado_em = p.get("publicado_em", "")
        if publicado_em:
            date = publicado_em[:10]
            if date not in calendar:
                calendar[date] = {"coletados": 0, "publicados": 0}
            calendar[date]["publicados"] += 1

    return calendar

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Affiliate Bot - Painel de Controle</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #fff;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        header {
            background: rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 30px;
            margin-bottom: 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: relative;
            z-index: 10;
        }

        h1 {
            font-size: 28px;
            font-weight: 700;
        }

        h1 span {
            color: #4ade80;
        }

        .header-buttons {
            display: flex;
            gap: 10px;
        }

        .refresh-btn {
            background: #4ade80;
            color: #1a1a2e;
            border: none;
            padding: 12px 24px;
            border-radius: 10px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.3s;
        }

        .refresh-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(74,222,128,0.4);
        }

        .cal-btn {
            background: #60a5fa;
        }

        .cal-btn:hover {
            background: #3b82f6;
            box-shadow: 0 5px 20px rgba(96,165,250,0.4);
        }

        .calendar-modal {
            display: none;
            position: fixed;
            z-index: 10000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.85);
            backdrop-filter: blur(10px);
            opacity: 0;
            transition: opacity 0.25s ease;
        }

        .calendar-modal.active {
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 1;
        }

        .calendar-modal-content {
            background: linear-gradient(145deg, #1e1e3f 0%, #16213e 100%);
            border-radius: 24px;
            padding: 30px;
            position: relative;
            width: 360px;
            border: 1px solid rgba(74,222,128,0.4);
            box-shadow: 0 30px 60px rgba(0,0,0,0.6), 0 0 30px rgba(74,222,128,0.1);
            transform: scale(0.85) translateY(20px);
            transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
        }

        .calendar-modal.active .calendar-modal-content {
            transform: scale(1) translateY(0);
        }

        .calendar-close {
            position: absolute;
            top: 15px;
            right: 20px;
            font-size: 28px;
            color: #94a3b8;
            cursor: pointer;
            transition: color 0.2s;
            line-height: 1;
        }

        .calendar-close:hover {
            color: #fff;
        }

        .calendar-close {
            position: absolute;
            top: 15px;
            right: 20px;
            font-size: 28px;
            color: #94a3b8;
            cursor: pointer;
        }

        .calendar-close:hover {
            color: #fff;
        }

        .mini-calendar {
            width: 100%;
        }

        .mini-cal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }

        .mini-cal-header button {
            background: rgba(255,255,255,0.1);
            border: none;
            color: #fff;
            width: 30px;
            height: 30px;
            border-radius: 6px;
            cursor: pointer;
        }

        .mini-cal-header button:hover {
            background: #4ade80;
            color: #1a1a2e;
        }

        .mini-cal-header span {
            font-size: 16px;
            font-weight: 600;
        }

        .mini-cal-weekdays {
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            gap: 3px;
            margin-bottom: 5px;
        }

        .mini-cal-weekdays div {
            text-align: center;
            font-size: 11px;
            color: #94a3b8;
            padding: 5px;
        }

        .mini-cal-days {
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            gap: 3px;
        }

        .mini-day {
            aspect-ratio: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 6px;
            cursor: pointer;
            font-size: 13px;
            background: rgba(255,255,255,0.05);
            transition: all 0.2s;
        }

        .mini-day:hover {
            background: rgba(255,255,255,0.15);
        }

        .mini-day.today {
            border: 2px solid #4ade80;
        }

        .mini-day.has-data {
            background: rgba(74,222,128,0.2);
        }

        .mini-day.selected {
            background: #4ade80;
            color: #1a1a2e;
            font-weight: 600;
        }

.mini-day.other-month {
                opacity: 0.3;
            }

        .date-detail-panel {
            display: none;
            background: rgba(255,255,255,0.1);
            border-radius: 16px;
            padding: 20px;
            margin-bottom: 20px;
        }

        .date-detail-panel.active {
            display: block;
        }

        .date-detail-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }

        .date-detail-header span {
            font-size: 18px;
            font-weight: 600;
        }

        .close-date-detail {
            background: none;
            border: none;
            color: #94a3b8;
            font-size: 24px;
            cursor: pointer;
        }

        .close-date-detail:hover {
            color: #fff;
        }

        .date-detail-stats {
            display: flex;
            gap: 15px;
            margin-bottom: 15px;
        }

        .date-detail-stats .date-stat {
            flex: 1;
            background: rgba(255,255,255,0.1);
            border-radius: 12px;
            padding: 12px;
            text-align: center;
        }

        .date-detail-stats .date-stat-number {
            font-size: 28px;
            font-weight: 700;
            color: #4ade80;
            display: block;
        }

        .date-detail-stats .date-stat-label {
            font-size: 11px;
            color: #94a3b8;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
            border-radius: 16px;
            padding: 25px;
            text-align: center;
        }
        
        .stat-card .number {
            font-size: 48px;
            font-weight: 700;
            color: #4ade80;
        }
        
        .stat-card .label {
            font-size: 14px;
            color: #94a3b8;
            margin-top: 5px;
        }
        
        .stat-card.total .number { color: #60a5fa; }
        .stat-card.shopee .number { color: #f472b6; }
        .stat-card.amazon .number { color: #fbbf24; }
        .stat-card.ml .number { color: #4ade80; }
        
        .section {
            background: rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 25px;
            margin-bottom: 30px;
        }
        
        .section h2 {
            font-size: 20px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .platform-tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }
        
        .platform-tab {
            background: rgba(255,255,255,0.1);
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            color: #fff;
            cursor: pointer;
            font-weight: 500;
            transition: all 0.3s;
        }
        
        .platform-tab:hover, .platform-tab.active {
            background: #4ade80;
            color: #1a1a2e;
        }
        
        .platform-tab.shopee { border-left: 3px solid #f472b6; }
        .platform-tab.amazon { border-left: 3px solid #fbbf24; }
        .platform-tab.ml { border-left: 3px solid #4ade80; }
        
        .products-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 15px;
        }
        
        .product-card {
            background: rgba(255,255,255,0.05);
            border-radius: 12px;
            padding: 20px;
            border: 1px solid rgba(255,255,255,0.1);
            transition: all 0.3s;
        }
        
        .product-card:hover {
            border-color: #4ade80;
            transform: translateY(-2px);
        }
        
        .product-card .platform {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            margin-bottom: 10px;
        }
        
        .product-card .platform.shopee { background: #f472b6; color: #fff; }
        .product-card .platform.amazon { background: #fbbf24; color: #1a1a2e; }
        .product-card .platform.ml { background: #4ade80; color: #1a1a2e; }
        
        .product-card .title {
            font-weight: 600;
            margin-bottom: 10px;
            line-height: 1.4;
        }
        
        .product-card .price {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 10px;
        }
        
        .product-card .original {
            text-decoration: line-through;
            color: #94a3b8;
        }
        
        .product-card .discount {
            color: #4ade80;
            font-weight: 600;
        }
        
        .product-card .current {
            font-size: 24px;
            font-weight: 700;
            color: #4ade80;
        }
        
        .product-card .meta {
            display: flex;
            gap: 15px;
            font-size: 13px;
            color: #94a3b8;
            margin-top: 10px;
        }
        
        .product-card .meta span {
            display: flex;
            align-items: center;
            gap: 5px;
        }
        
        .empty-state {
            text-align: center;
            padding: 50px;
            color: #94a3b8;
        }
        
        .chart-section {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }
        
        .chart-card {
            background: rgba(255,255,255,0.05);
            border-radius: 16px;
            padding: 20px;
        }
        
        .bar-chart {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }
        
        .bar-item {
            display: flex;
            align-items: center;
            gap: 15px;
        }
        
        .bar-label {
            width: 100px;
            font-size: 14px;
        }
        
        .bar-container {
            flex: 1;
            height: 30px;
            background: rgba(255,255,255,0.1);
            border-radius: 8px;
            overflow: hidden;
        }
        
        .bar-value {
            height: 100%;
            border-radius: 8px;
            display: flex;
            align-items: center;
            padding-left: 10px;
            font-weight: 600;
            font-size: 14px;
        }
        
        .bar-value.shopee { background: #f472b6; }
        .bar-value.amazon { background: #fbbf24; color: #1a1a2e; }
        .bar-value.ml { background: #4ade80; color: #1a1a2e; }
        
        .last-updated {
            text-align: center;
            color: #94a3b8;
            font-size: 13px;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Affiliate Bot <span>Painel</span></h1>
            <div class="header-buttons">
                <button class="refresh-btn" onclick="location.reload()">Atualizar</button>
                <button class="refresh-btn cal-btn" onclick="toggleCalendarModal()">Calendario</button>
            </div>
        </header>

        <div class="calendar-modal" id="calendarModal" onclick="if(event.target === this) toggleCalendarModal()">
            <div class="calendar-modal-content">
                <span class="calendar-close" onclick="toggleCalendarModal()">&times;</span>
                <div class="mini-calendar">
                    <div class="mini-cal-header">
                        <button onclick="changeMiniMonth(-1)">&#8249;</button>
                        <span id="miniCurrentMonth"></span>
                        <button onclick="changeMiniMonth(1)">&#8250;</button>
                    </div>
                    <div class="mini-cal-weekdays">
                        <div>D</div><div>S</div><div>T</div><div>Q</div><div>S</div><div>S</div><div>S</div>
                    </div>
                    <div class="mini-cal-days" id="miniCalendarDays"></div>
                </div>
            </div>
        </div>

        <div class="date-detail-panel" id="dateDetailPanel">
            <div class="date-detail-header">
                <span id="selectedDateTitle">Selecione uma data</span>
                <button class="close-date-detail" onclick="closeDateDetail()">&times;</button>
            </div>
            <div class="date-detail-stats">
                <div class="date-stat">
                    <span class="date-stat-number" id="collectedDay">0</span>
                    <span class="date-stat-label">Coletados</span>
                </div>
                <div class="date-stat">
                    <span class="date-stat-number" id="publishedDay">0</span>
                    <span class="date-stat-label">Publicados</span>
                </div>
            </div>
            <div id="dayProductsList"></div>
        </div>

        <div class="stats-grid">
            <div class="stat-card total">
                <div class="number">{{ stats.total_vendas }}</div>
                <div class="label">Total de Vendas</div>
            </div>
            <div class="stat-card shopee">
                <div class="number">{{ stats.por_plataforma.shopee }}</div>
                <div class="label">Shopee</div>
            </div>
            <div class="stat-card amazon">
                <div class="number">{{ stats.por_plataforma.amazon }}</div>
                <div class="label">Amazon</div>
            </div>
            <div class="stat-card ml">
                <div class="number">{{ stats.por_plataforma.mercadolivre }}</div>
                <div class="label">Mercado Livre</div>
            </div>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="number">{{ stats.vendas_hoje }}</div>
                <div class="label">Vendas Hoje</div>
            </div>
            <div class="stat-card">
                <div class="number">{{ stats.vendas_semana }}</div>
                <div class="label">Vendas na Semana</div>
            </div>
            <div class="stat-card">
                <div class="number">{{ products.shopee|length + products.amazon|length + products.mercadolivre|length }}</div>
                <div class="label">Produtos Coletados</div>
            </div>
            <div class="stat-card">
                <div class="number">{{ stats.ultima_publicacao or '--' }}</div>
                <div class="label">Última Publicação</div>
            </div>
        </div>

        <div class="section">
            <h2>📊 Distribuição por Plataforma</h2>
            <div class="chart-section">
                <div class="chart-card">
                    <h3 style="margin-bottom: 15px; font-size: 16px;">Vendas por Plataforma</h3>
                    <div class="bar-chart">
                        <div class="bar-item">
                            <span class="bar-label">Shopee</span>
                            <div class="bar-container">
                                <div class="bar-value shopee" style="width: {{ (stats.por_plataforma.shopee / (stats.total_vendas or 1)) * 100 }}%">{{ stats.por_plataforma.shopee }}</div>
                            </div>
                        </div>
                        <div class="bar-item">
                            <span class="bar-label">Amazon</span>
                            <div class="bar-container">
                                <div class="bar-value amazon" style="width: {{ (stats.por_plataforma.amazon / (stats.total_vendas or 1)) * 100 }}%">{{ stats.por_plataforma.amazon }}</div>
                            </div>
                        </div>
                        <div class="bar-item">
                            <span class="bar-label">ML</span>
                            <div class="bar-container">
                                <div class="bar-value ml" style="width: {{ (stats.por_plataforma.mercadolivre / (stats.total_vendas or 1)) * 100 }}%">{{ stats.por_plataforma.mercadolivre }}</div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="chart-card">
                    <h3 style="margin-bottom: 15px; font-size: 16px;">Produtos Coletados</h3>
                    <div class="bar-chart">
                        <div class="bar-item">
                            <span class="bar-label">Shopee</span>
                            <div class="bar-container">
                                <div class="bar-value shopee" style="width: {{ (products.shopee|length / ((products.shopee|length + products.amazon|length + products.mercadolivre|length) or 1)) * 100 }}%">{{ products.shopee|length }}</div>
                            </div>
                        </div>
                        <div class="bar-item">
                            <span class="bar-label">Amazon</span>
                            <div class="bar-container">
                                <div class="bar-value amazon" style="width: {{ (products.amazon|length / ((products.shopee|length + products.amazon|length + products.mercadolivre|length) or 1)) * 100 }}%">{{ products.amazon|length }}</div>
                            </div>
                        </div>
                        <div class="bar-item">
                            <span class="bar-label">ML</span>
                            <div class="bar-container">
                                <div class="bar-value ml" style="width: {{ (products.mercadolivre|length / ((products.shopee|length + products.amazon|length + products.mercadolivre|length) or 1)) * 100 }}%">{{ products.mercadolivre|length }}</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2>🛍️ Produtos Coletados por Plataforma</h2>
            <div class="platform-tabs">
                <button class="platform-tab active" onclick="filterPlatform('all')">Todos ({{ products.shopee|length + products.amazon|length + products.mercadolivre|length }})</button>
                <button class="platform-tab shopee" onclick="filterPlatform('shopee')">Shopee ({{ products.shopee|length }})</button>
                <button class="platform-tab amazon" onclick="filterPlatform('amazon')">Amazon ({{ products.amazon|length }})</button>
                <button class="platform-tab ml" onclick="filterPlatform('mercadolivre')">Mercado Livre ({{ products.mercadolivre|length }})</button>
            </div>
            <div class="products-grid" id="productsGrid">
                {% for product in products.shopee + products.amazon + products.mercadolivre %}
                <div class="product-card" data-platform="{{ product.plataforma }}">
                    <span class="platform {{ product.plataforma }}">{{ product.plataforma }}</span>
                    <div class="title">{{ product.titulo[:80] }}...</div>
                    <div class="price">
                        {% if product.preco_original > product.preco_desconto %}
                        <span class="original">R$ {{ "%.2f"|format(product.preco_original) }}</span>
                        <span class="discount">-{{ product.percentual_desconto }}%</span>
                        {% endif %}
                        <span class="current">R$ {{ "%.2f"|format(product.preco_desconto or product.preco_original) }}</span>
                    </div>
                    <div class="meta">
                        {% if product.rating > 0 %}<span>⭐ {{ "%.1f"|format(product.rating) }}</span>{% endif %}
                        {% if product.vendas > 0 %}<span>🔥 {{ product.vendas }}</span>{% endif %}
                        {% if product.comissao > 0 %}<span>💰 {{ "%.1f"|format(product.comissao) }}%</span>{% endif %}
                        <span>📊 Score: {{ "%.0f"|format(product.score or 0) }}</span>
                    </div>
                </div>
                {% endfor %}
                {% if (products.shopee + products.amazon + products.mercadolivre)|length == 0 %}
                <div class="empty-state">
                    <p>Nenhum produto coletado ainda.</p>
                    <p>Execute o bot para coletar produtos.</p>
                </div>
                {% endif %}
            </div>
        </div>
        
        <div class="last-updated">
            Última atualização: {{ last_updated }}
        </div>
    </div>
    
    <script>
        let calendarData = {};
        let miniDate = new Date();

        async function loadCalendarData() {
            const response = await fetch('/api/calendar');
            calendarData = await response.json();
        }

        function toggleCalendarModal() {
            const modal = document.getElementById('calendarModal');
            modal.classList.toggle('active');
            renderMiniCalendar();
        }

        function changeMiniMonth(delta) {
            miniDate.setMonth(miniDate.getMonth() + delta);
            renderMiniCalendar();
        }

        function renderMiniCalendar() {
            const year = miniDate.getFullYear();
            const month = miniDate.getMonth();

            const monthNames = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
                               'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
            document.getElementById('miniCurrentMonth').textContent = `${monthNames[month]} ${year}`;

            const firstDay = new Date(year, month, 1).getDay();
            const daysInMonth = new Date(year, month + 1, 0).getDate();
            const daysInPrevMonth = new Date(year, month, 0).getDate();

            const today = new Date();
            const todayStr = today.toISOString().slice(0, 10);

            let html = '';
            for (let i = firstDay - 1; i >= 0; i--) {
                const day = daysInPrevMonth - i;
                html += `<div class="mini-day other-month">${day}</div>`;
            }

            for (let day = 1; day <= daysInMonth; day++) {
                const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
                const data = calendarData[dateStr] || { coletados: 0, publicados: 0 };
                const hasData = data.coletados > 0 || data.publicados > 0;
                const isToday = dateStr === todayStr;

                html += `<div class="mini-day ${isToday ? 'today' : ''} ${hasData ? 'has-data' : ''}"
                             onclick="goToDate('${dateStr}')">${day}</div>`;
            }

            const remaining = 42 - (firstDay + daysInMonth);
            for (let day = 1; day <= remaining; day++) {
                html += `<div class="mini-day other-month">${day}</div>`;
            }

            document.getElementById('miniCalendarDays').innerHTML = html;
        }

        async function goToDate(dateStr) {
            toggleCalendarModal();
            const response = await fetch(`/api/date/${dateStr}`);
            const data = await response.json();

            const dateObj = new Date(dateStr);
            const dateInfo = document.getElementById('dateDetailPanel');
            dateInfo.classList.add('active');

            const dayNames = ['Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado'];
            document.getElementById('selectedDateTitle').textContent =
                `${dayNames[dateObj.getDay()]}, ${dateObj.getDate()} de ${dateObj.toLocaleString('pt-BR', { month: 'long' })}`;

            document.getElementById('collectedDay').textContent = data.total_coletados;
            document.getElementById('publishedDay').textContent = data.total_publicados;

            const listContainer = document.getElementById('dayProductsList');
            if (data.publicados.length === 0 && data.coletados.length === 0) {
                listContainer.innerHTML = '<p style="color: #94a3b8; text-align: center;">Nenhuma atividade nesta data.</p>';
            } else {
                let html = '<h4 style="margin: 15px 0 10px 0;">Vendas Publicadas</h4>';
                if (data.publicados.length === 0) {
                    html += '<p style="color: #94a3b8;">Nenhuma venda publicada.</p>';
                } else {
                    data.publicados.forEach(p => {
                        html += `<div class="day-product-item">
                            <div class="day-product-info">
                                <div class="day-product-title">${p.titulo || 'Produto'}</div>
                                <div class="day-product-meta">${p.plataforma} | Score: ${Math.round(p.score || 0)}</div>
                            </div>
                            <div class="day-product-price">R$ ${Number(p.preco).toFixed(2)}</div>
                        </div>`;
                    });
                }
                listContainer.innerHTML = html;
            }
        }

        function closeDateDetail() {
            document.getElementById('dateDetailPanel').classList.remove('active');
        }

        function filterPlatform(platform) {
            const cards = document.querySelectorAll('.product-card');
            const tabs = document.querySelectorAll('.platform-tab');
            tabs.forEach(tab => tab.classList.remove('active'));
            event.target.classList.add('active');
            cards.forEach(card => {
                if (platform === 'all' || card.dataset.platform === platform) {
                    card.style.display = 'block';
                } else {
                    card.style.display = 'none';
                }
            });
        }

        loadCalendarData();
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    products = get_products_by_platform()
    stats = get_published_stats()
    last_updated = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    return render_template_string(HTML_TEMPLATE, 
                                   products=products, 
                                   stats=stats,
                                   last_updated=last_updated)

@app.route("/api/products")
def api_products():
    return jsonify(get_products_by_platform())

@app.route("/api/stats")
def api_stats():
    return jsonify(get_published_stats())

@app.route("/api/add_product", methods=["POST"])
def add_product():
    data = request.json
    products = load_json_file(PRODUCTS_FILE, [])
    products.append({
        "id": data.get("id", ""),
        "plataforma": data.get("plataforma", ""),
        "titulo": data.get("titulo", ""),
        "preco_original": data.get("preco_original", 0),
        "preco_desconto": data.get("preco_desconto", 0),
        "percentual_desconto": data.get("percentual_desconto", 0),
        "comissao": data.get("comissao", 0),
        "rating": data.get("rating", 0),
        "vendas": data.get("vendas", 0),
        "url_afiliado": data.get("url_afiliado", ""),
        "score": data.get("score", 0),
        "coletado_em": datetime.now().isoformat()
    })
    save_json_file(PRODUCTS_FILE, products)
    return jsonify({"status": "ok", "total": len(products)})

@app.route("/api/mark_published", methods=["POST"])
def mark_published():
    data = request.json
    published = load_json_file(PUBLISHED_FILE, [])
    published.append({
        "id": data.get("id", ""),
        "plataforma": data.get("plataforma", ""),
        "titulo": data.get("titulo", ""),
        "preco": data.get("preco_desconto", 0),
        "publicado_em": datetime.now().isoformat()
    })
    save_json_file(PUBLISHED_FILE, published)
    return jsonify({"status": "ok", "total": len(published)})

@app.route("/api/calendar")
def api_calendar():
    return jsonify(get_calendar_data())

@app.route("/api/date/<date_str>")
def api_date(date_str):
    return jsonify(get_products_by_date(date_str))

if __name__ == "__main__":
    print("=" * 50)
    print("Affiliate Bot Dashboard")
    print("   Acesse: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)