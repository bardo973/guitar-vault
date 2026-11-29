import streamlit as st
import streamlit.components.v1 as components
import json
import os
import re
import base64
import unicodedata
import io, zipfile
from datetime import datetime, timedelta
from html import escape as html_escape
from urllib.parse import quote_plus
from PIL import Image, ImageOps

try:
    import requests
except Exception:
    requests = None

# ═══════════════════════════════════════════════════════════
#  CONFIGURAZIONE PAGINA
# ═══════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Guitar Rack & Vault Pro",
    page_icon="🎸",
    layout="wide"
)

DB_FILE = "vault_data.json"
UPLOAD_DIR = "uploads"
BG_IMAGE_PATH = "IMG_20210104_160719.jpg"

if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# ═══════════════════════════════════════════════════════════
#  TEMA — CARATTERE VINTAGE / ROCK MIGLIORATO
# ═══════════════════════════════════════════════════════════
def set_rock_theme(bg_image_path=None):
    # Palette — elegante dark premium
    SILVER = "#C8C8C8"
    SILVER_LIGHT = "#E8E8E8"
    SILVER_DARK = "#707070"
    GOLD = "#C9A96E"
    IVORY = "#F5F0E8"
    CHARCOAL = "#0F0F0F"
    SURFACE = "#1A1A1A"
    SURFACE_ELEV = "#222222"
    ACCENT = "#C9A96E"
    ACCENT_DIM = "#8B7355"

    base_css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;500;600;700&family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');

    .stApp {{
        background: {CHARCOAL};
        background-attachment: fixed;
    }}
    """

    if bg_image_path and os.path.exists(bg_image_path):
        with open(bg_image_path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode()
        base_css += f"""
    .stApp::before {{
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        background-image: url("data:image/jpeg;base64,{encoded}");
        background-size: cover;
        background-position: center;
        opacity: 0.06;
        z-index: -1;
        pointer-events: none;
        filter: grayscale(60%) contrast(1.2) brightness(0.6);
    }}
    """

    base_css += f"""
    /* Subtle grain texture overlay */
    .stApp::after {{
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.03'/%3E%3C/svg%3E");
        pointer-events: none;
        z-index: 9999;
    }}

    @keyframes fadeIn {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
    }}
    @keyframes fadeInUp {{
        from {{ opacity: 0; transform: translateY(20px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes slideIn {{
        from {{ opacity: 0; transform: translateX(-15px); }}
        to {{ opacity: 1; transform: translateX(0); }}
    }}
    @keyframes shimmer {{
        0% {{ background-position: -200% 0; }}
        100% {{ background-position: 200% 0; }}
    }}
    @keyframes gentlePulse {{
        0%, 100% {{ opacity: 0.8; }}
        50% {{ opacity: 1; }}
    }}
    @keyframes borderGlow {{
        0%, 100% {{ border-color: rgba(201,169,110,0.15); }}
        50% {{ border-color: rgba(201,169,110,0.35); }}
    }}

    [data-testid="stHeader"] {{
        background: {CHARCOAL} !important;
        border-bottom: 1px solid rgba(201,169,110,0.08) !important;
    }}

    /* TITOLI — Playfair Display elegante */
    h1 {{
        font-family: 'Playfair Display', serif !important;
        color: {IVORY} !important;
        letter-spacing: 4px !important;
        font-size: 2.4rem !important;
        text-align: center !important;
        margin-bottom: 0.3rem !important;
        font-weight: 600 !important;
        text-transform: uppercase !important;
        line-height: 1.2 !important;
    }}
    h2 {{
        font-family: 'Playfair Display', serif !important;
        color: {SILVER} !important;
        letter-spacing: 3px !important;
        font-weight: 500 !important;
        text-transform: uppercase !important;
        font-size: 1.3rem !important;
        margin-bottom: 1rem !important;
        border-bottom: 1px solid rgba(201,169,110,0.12);
        padding-bottom: 8px;
        animation: fadeInUp 0.5s ease-out !important;
    }}
    h3 {{
        font-family: 'Playfair Display', serif !important;
        color: {SILVER_DARK} !important;
        letter-spacing: 2px !important;
        font-weight: 400 !important;
        text-transform: uppercase !important;
        font-size: 1rem !important;
    }}

    /* Testo generale — Inter pulito */
    p, label, .stMarkdown {{
        color: {SILVER_DARK} !important;
        font-family: 'Inter', sans-serif !important;
        font-weight: 300 !important;
        letter-spacing: 0.3px !important;
        line-height: 1.65 !important;
    }}

    /* Metriche — JetBrains Mono per look tecnico */
    div[data-testid="stMetricValue"] {{
        color: {SILVER_LIGHT} !important;
        font-family: 'JetBrains Mono', monospace !important;
        font-weight: 500 !important;
        font-size: 1.7rem !important;
        letter-spacing: -0.5px !important;
    }}
    div[data-testid="stMetricLabel"] {{
        color: {SILVER_DARK} !important;
        font-family: 'Playfair Display', serif !important;
        font-weight: 400 !important;
        letter-spacing: 2px !important;
        text-transform: uppercase !important;
        font-size: 0.7rem !important;
    }}

    /* Bottoni — stile premium dark */
    .stButton > button {{
        background: {SURFACE} !important;
        color: {SILVER} !important;
        border: 1px solid rgba(201,169,110,0.15) !important;
        border-radius: 4px !important;
        font-family: 'Inter', sans-serif !important;
        letter-spacing: 2px !important;
        text-transform: uppercase !important;
        font-size: 0.75rem !important;
        font-weight: 500 !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.4) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        position: relative;
        overflow: hidden;
    }}
    .stButton > button::before {{
        content: "";
        position: absolute;
        top: 0; left: -100%;
        width: 100%; height: 100%;
        background: linear-gradient(90deg, transparent, rgba(201,169,110,0.06), transparent);
        transition: left 0.5s ease;
    }}
    .stButton > button:hover::before {{
        left: 100%;
    }}
    .stButton > button:hover {{
        border-color: rgba(201,169,110,0.4) !important;
        box-shadow: 0 4px 16px rgba(0,0,0,0.5), 0 0 20px rgba(201,169,110,0.06) !important;
        color: {IVORY} !important;
        transform: translateY(-1px) !important;
    }}
    .stButton > button:active {{
        transform: translateY(0px) !important;
        box-shadow: 0 1px 4px rgba(0,0,0,0.4) !important;
    }}
    .stButton > button[kind="primary"] {{
        background: linear-gradient(145deg, {SURFACE_ELEV}, {SURFACE}) !important;
        border: 1px solid rgba(201,169,110,0.25) !important;
        box-shadow: 0 0 12px rgba(201,169,110,0.05) !important;
    }}
    .stButton > button[kind="primary"]:hover {{
        box-shadow: 0 0 20px rgba(201,169,110,0.1), 0 4px 16px rgba(0,0,0,0.5) !important;
        border-color: rgba(201,169,110,0.5) !important;
    }}
    /* Etichette dei bottoni leggibili (ereditano il colore del bottone) */
    .stButton > button p,
    .stButton > button span,
    .stButton > button div {{
        color: inherit !important;
        font-family: 'Inter', sans-serif !important;
        letter-spacing: 1.6px !important;
    }}
    .stButton > button[kind="primary"] p {{
        color: {IVORY} !important;
    }}

    /* Download e uploader in tema scuro (prima erano bianchi) */
    div[data-testid="stDownloadButton"] button,
    div[data-testid="stFileUploader"] button,
    section[data-testid="stFileUploaderDropzone"] button {{
        background: {SURFACE} !important;
        color: {SILVER} !important;
        border: 1px solid rgba(201,169,110,0.18) !important;
        border-radius: 4px !important;
        font-family: 'Inter', sans-serif !important;
        letter-spacing: 2px !important;
        text-transform: uppercase !important;
        font-size: 0.72rem !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.35) !important;
    }}
    div[data-testid="stDownloadButton"] button:hover,
    div[data-testid="stFileUploader"] button:hover,
    section[data-testid="stFileUploaderDropzone"] button:hover {{
        border-color: rgba(201,169,110,0.45) !important;
        color: {IVORY} !important;
    }}
    div[data-testid="stDownloadButton"] button p,
    div[data-testid="stFileUploader"] button p,
    section[data-testid="stFileUploaderDropzone"] button p {{
        color: inherit !important;
    }}
    section[data-testid="stFileUploaderDropzone"] {{
        background: rgba(26,26,26,0.75) !important;
        border: 1px solid rgba(201,169,110,0.10) !important;
        border-radius: 6px !important;
    }}
    section[data-testid="stFileUploaderDropzone"] small,
    section[data-testid="stFileUploaderDropzone"] span {{
        color: #7A7A7A !important;
    }}

    /* Card / Container — vetro scuro elegante */
    div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {{
        background: {SURFACE} !important;
        border: 1px solid rgba(201,169,110,0.08) !important;
        border-radius: 6px !important;
        box-shadow: 0 4px 20px rgba(0,0,0,0.4) !important;
        animation: fadeInUp 0.5s ease-out !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}
    div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
        transform: translateY(-3px) !important;
        box-shadow: 0 8px 28px rgba(0,0,0,0.5), 0 0 16px rgba(201,169,110,0.04) !important;
        border-color: rgba(201,169,110,0.15) !important;
    }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background: {CHARCOAL} !important;
        border-right: 1px solid rgba(201,169,110,0.06) !important;
    }}
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {{
        color: {SILVER} !important;
        font-family: 'Playfair Display', serif !important;
        letter-spacing: 3px !important;
        text-transform: uppercase !important;
    }}

    /* Input */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div {{
        background: {CHARCOAL} !important;
        border: 1px solid rgba(201,169,110,0.1) !important;
        color: {SILVER_LIGHT} !important;
        border-radius: 4px !important;
        font-family: 'Inter', sans-serif !important;
        transition: all 0.3s ease !important;
    }}
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus {{
        border-color: rgba(201,169,110,0.3) !important;
        box-shadow: 0 0 8px rgba(201,169,110,0.06) !important;
    }}
    .stFileUploader > div {{
        background: {SURFACE} !important;
        border: 1px dashed rgba(201,169,110,0.15) !important;
        border-radius: 4px !important;
        transition: all 0.3s ease !important;
    }}
    .stFileUploader > div:hover {{
        border-color: rgba(201,169,110,0.3) !important;
        background: {SURFACE_ELEV} !important;
    }}

    /* Scrollbar */
    ::-webkit-scrollbar {{ width: 5px; }}
    ::-webkit-scrollbar-track {{ background: {CHARCOAL}; }}
    ::-webkit-scrollbar-thumb {{ background: linear-gradient(180deg, {SILVER_DARK}, {SILVER}30, {SILVER_DARK}); border-radius: 3px; }}

    hr {{
        border: none !important; height: 1px !important;
        background: linear-gradient(90deg, transparent, rgba(201,169,110,0.15), transparent) !important;
        margin: 1.5rem 0 !important;
    }}

    /* Tabs */
    button[data-baseweb="tab"] {{ 
        color: {SILVER_DARK} !important; 
        font-family: 'Playfair Display', serif !important; 
        letter-spacing: 2px !important; 
        text-transform: uppercase !important; 
        font-size: 0.8rem !important;
        transition: all 0.3s ease !important;
        position: relative;
        font-weight: 500 !important;
    }}
    button[data-baseweb="tab"]:hover {{
        color: {SILVER} !important;
    }}
    button[data-baseweb="tab"][aria-selected="true"] {{ 
        color: {IVORY} !important; 
        border-bottom: 2px solid {ACCENT} !important;
    }}

    /* Immagini */
    img {{ 
        border-radius: 4px !important; 
        border: 1px solid rgba(201,169,110,0.06) !important;
        transition: transform 0.45s cubic-bezier(0.22, 0.61, 0.36, 1), filter 0.35s ease !important;
    }}

    /* ═══════════════════════════════════════════════════════
       FOTO CON LENTE DINAMICA
       (il cerchio segue il mouse e mostra il dettaglio 1:1)
       ═══════════════════════════════════════════════════════ */
    div[data-testid="stImage"],
    div[data-testid="stImageContainer"],
    div[data-testid="stImage"] > div {{
        overflow: hidden !important;
        border-radius: 6px !important;
        position: relative !important;
        background: #0B0B0B !important;
    }}

    div[data-testid="stImage"] img,
    div[data-testid="stImageContainer"] img {{
        border-radius: 6px !important;
        display: block !important;
    }}

    /* Il componente della foto non deve avere bordi/margini extra */
    div[data-testid="stIFrame"],
    iframe[title="streamlit_component"] {{
        border: none !important;
        border-radius: 6px !important;
        overflow: hidden !important;
        line-height: 0 !important;
    }}

    /* Badge categorie */
    .cat-badge {{
        display: inline-block;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.7rem;
        font-family: 'Inter', sans-serif;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        font-weight: 500;
        border: 1px solid;
        animation: fadeInUp 0.4s ease-out;
    }}

    /* Progress bar */
    .setup-bar-container {{
        width: 100%;
        height: 3px;
        background: {CHARCOAL};
        border-radius: 2px;
        overflow: hidden;
        position: relative;
    }}
    .setup-bar-fill {{
        height: 100%;
        border-radius: 2px;
        transition: width 1s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }}
    .setup-bar-fill::after {{
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
        background-size: 200% 100%;
        animation: shimmer 2s infinite;
    }}

    /* Alert metriche */
    .metric-urgent {{
        animation: gentlePulse 2s infinite;
        border-radius: 4px;
        padding: 4px 8px;
    }}

    /* Galleria Polaroid */
    .polaroid {{
        background: {SURFACE};
        padding: 8px 8px 20px 8px;
        border-radius: 4px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid rgba(201,169,110,0.05);
    }}
    .polaroid:hover {{
        transform: translateY(-4px);
        box-shadow: 0 12px 28px rgba(0,0,0,0.4), 0 0 16px rgba(201,169,110,0.04);
    }}

    /* Wishlist priority glow */
    .priority-high {{ box-shadow: 0 0 12px rgba(244, 67, 54, 0.1) !important; border-color: rgba(244, 67, 54, 0.25) !important; }}
    .priority-medium {{ box-shadow: 0 0 12px rgba(255, 193, 7, 0.08) !important; border-color: rgba(255, 193, 7, 0.18) !important; }}
    .priority-low {{ box-shadow: 0 0 12px rgba(76, 175, 80, 0.08) !important; border-color: rgba(76, 175, 80, 0.18) !important; }}

    /* Stagger animation */
    .stagger-1 {{ animation-delay: 0.05s !important; }}
    .stagger-2 {{ animation-delay: 0.1s !important; }}
    .stagger-3 {{ animation-delay: 0.15s !important; }}
    .stagger-4 {{ animation-delay: 0.2s !important; }}
    .stagger-5 {{ animation-delay: 0.25s !important; }}
    .stagger-6 {{ animation-delay: 0.3s !important; }}

    /* Form container */
    div[data-testid="stForm"] {{
        background: {SURFACE} !important;
        border: 1px solid rgba(201,169,110,0.06) !important;
        border-radius: 6px !important;
        padding: 1rem !important;
    }}

    /* Expander */
    details {{
        background: {SURFACE} !important;
        border: 1px solid rgba(201,169,110,0.05) !important;
        border-radius: 4px !important;
    }}

    /* Premium card styles */
    .shimmer-card {{ position: relative; border-radius: 12px; padding: 2px; overflow: hidden; background: {SURFACE}; }}
    .shimmer-card::before {{ content: ""; position: absolute; inset: -100%; background: conic-gradient(from 0deg, transparent 0%, {ACCENT} 12%, #fffbe8 20%, {SILVER} 32%, transparent 45%, transparent 100%); opacity: 0; transition: opacity 0.5s; animation: shimmerSpin 3.5s linear infinite; }}
    .shimmer-card:hover::before {{ opacity: 1; }}
    .shimmer-card-inner {{ position: relative; border-radius: 10px; background: {CHARCOAL}; padding: 28px; border: 1px solid rgba(201,169,110,0.08); }}
    .spotlight-card {{ position: relative; overflow: hidden; border-radius: 12px; border: 1px solid rgba(201,169,110,0.08); background: {CHARCOAL}; padding: 28px; transition: border-color 0.5s; }}
    .spotlight-card:hover {{ border-color: rgba(201,169,110,0.2); }}
    .spotlight-card::before {{ content: ""; position: absolute; inset: 0; background: radial-gradient(340px circle at var(--mx, 50%) var(--my, 50%), rgba(201,169,110,0.12), rgba(255,255,255,0.04) 40%, transparent 70%); opacity: 0; transition: opacity 0.3s; pointer-events: none; }}
    .spotlight-card:hover::before {{ opacity: 1; }}

    /* ─── Ricerca Web IA ─── */
    .wr-head {{ border-left: 2px solid {ACCENT}; padding-left: 12px; margin-bottom: 10px; }}
    .wr-head-row {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; width:100%; }}
    .wr-badge {{ font-family:'JetBrains Mono',monospace; font-size:0.6rem; letter-spacing:1.5px; color:{ACCENT}; border:1px solid rgba(201,169,110,0.3); background:rgba(201,169,110,0.06); border-radius:3px; padding:3px 7px; }}
    .wr-updated {{ font-family:'JetBrains Mono',monospace; font-size:0.62rem; color:#8A857C; letter-spacing:0.5px; white-space:nowrap; }}
    .wr-title {{ font-family:'Playfair Display',serif; color:{IVORY}; font-size:1rem; letter-spacing:0.5px; margin-top:6px; }}
    .wr-lead {{ color:#D9D3C7; font-size:0.82rem; line-height:1.6; margin:0 0 12px; }}
    .wr-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:8px; }}
    .wr-block {{ background:rgba(201,169,110,0.025); border:1px solid rgba(201,169,110,0.08); border-radius:4px; padding:9px 11px; }}
    .wr-block h5 {{ margin:0 0 5px; font-family:'JetBrains Mono',monospace; font-size:0.62rem; letter-spacing:1.2px; text-transform:uppercase; color:{ACCENT}; font-weight:500; }}
    .wr-block p {{ margin:0; color:#B8B2A6; font-size:0.76rem; line-height:1.55; }}
    .wr-ln, .wr-li {{ display:block; }}
    .wr-li {{ padding-left:10px; text-indent:-9px; margin:1px 0; }}
    .wr-sources {{ margin-top:12px; display:flex; flex-wrap:wrap; gap:8px 14px; align-items:center; }}
    .wr-sources > span {{ font-family:'JetBrains Mono',monospace; font-size:0.6rem; letter-spacing:1.5px; color:#606060; }}
    .wr-sources a {{ color:{ACCENT} !important; font-size:0.72rem; text-decoration:none !important; border-bottom:1px dotted rgba(201,169,110,0.4); }}
    .wr-sources a:hover {{ color:{IVORY} !important; }}
    .wr-note {{ margin-top:10px; font-size:0.62rem; color:#77726A; letter-spacing:0.3px; }}
    .wr-links {{ display:flex; flex-wrap:wrap; gap:6px; margin:10px 0 12px; }}
    .wr-btn {{ display:inline-block; padding:6px 10px; border:1px solid rgba(201,169,110,0.22); border-radius:3px; background:rgba(201,169,110,0.04); color:{ACCENT} !important; text-decoration:none !important; font-family:'JetBrains Mono',monospace; font-size:0.66rem; letter-spacing:0.4px; }}
    .wr-btn:hover {{ background:rgba(201,169,110,0.12); border-color:rgba(201,169,110,0.45); color:{IVORY} !important; }}
    .wr-empty {{ border:1px dashed rgba(201,169,110,0.2); border-radius:5px; padding:14px 16px; color:#8F897E; font-size:0.8rem; line-height:1.6; background:rgba(201,169,110,0.02); }}
    </style>
    """
    st.markdown(base_css, unsafe_allow_html=True)

set_rock_theme(BG_IMAGE_PATH)


# ═══════════════════════════════════════════════════════════
#  DATI DEFAULT & MIGRAZIONE
# ═══════════════════════════════════════════════════════════
DEFAULT_GUITARS = [
    {
        "id": "g-1",
        "brand": "Fender",
        "model": "American Professional II Stratocaster",
        "category": "Elettrica",
        "year": 2021,
        "serialNumber": "US210984",
        "factory": "Corona, USA",
        "condition": "Mint",
        "pricePaid": 1850,
        "marketValue": 1950,
        "body": "Alder con finitura Gloss Urethane",
        "neckWood": "Acero, Bolt-On",
        "fretboard": "Palissandro, 22 tasti",
        "pickups": "SSS - 3x V-Mod II Single-Coil",
        "hardware": "Tremolo 2 punti",
        "stringGauge": "0.010-0.046",
        "lastSetup": "2026-03-10",
        "notes": "Azione molto bassa, setup Mi Standard",
        "imagePath": "",
        "webResearch": {},
        "maintenanceLog": []
    }
]

DEFAULT_WISHLIST = []
DEFAULT_GEAR = []

# ─── Tipi di attrezzatura (Amplificatori / Modeler / Pedali) ───
GEAR_TYPES = ["Amplificatore", "Modeler", "Pedale"]
GEAR_TYPE_EMOJI = {"Amplificatore": "📻", "Modeler": "🧠", "Pedale": "🎛️"}
GEAR_TYPE_COLORS = {"Amplificatore": "#C9A96E", "Modeler": "#7FB3D5", "Pedale": "#C98A6E"}
GEAR_TECH = {
    "Amplificatore": ["Valvolare", "Solid State", "Ibrido", "Combo", "Testata", "Cabinet"],
    "Modeler": ["Multi-effetto", "Profiler", "IR Loader", "Software/Plugin", "Amp Modeler"],
    "Pedale": ["Distorsione", "Overdrive", "Fuzz", "Delay", "Reverb", "Chorus", "Modulazione", "Wah", "Compressore", "Boost", "Tuner", "Looper", "Altro"],
}
GEAR_CONDITIONS = ["Nuovo", "Ottimo", "Buono", "Usurato", "Da riparare"]

# ═══════════════════════════════════════════════════════════
#  RICERCA WEB IA — ARCHIVIO SCHEDE MODELLO (offline)
#  Dati raccolti da ricerca web e salvati nel file locale.
#  L'app non si collega a internet: i pulsanti aprono il browser.
# ═══════════════════════════════════════════════════════════
RESEARCH_DB = [
    {
        "aliases": ["fender american professional ii stratocaster", "american pro ii strat", "am pro ii strat"],
        "data": {
            "title": "Fender American Professional II Stratocaster",
            "summary": "La Stratocaster 'di serie' americana di fascia alta: il punto di equilibrio tra suono vintage e affidabilità moderna. Corpo in ontano (o pino tostato su alcuni colori), manico Deep C con bordi arrotondati, pickup V-Mod II e ponte a 2 punti con blocco in acciaio laminato a freddo.",
            "history": "• Presentata a ottobre 2020 come erede della American Professional (2017)\n• Prodotta a Corona, California (USA)\n• All'uscita costava 1.499-1.599 $ nella versione SSS\n• Resta il modello di riferimento Fender USA sotto la fascia Custom Shop",
            "specs": "• Scala 25,5\" (648 mm)\n• Corpo in ontano o pino tostato\n• Manico in acero, profilo Deep \"C\"\n• Tastiera 9,5\", 22 tasti narrow tall\n• Capotasto in osso, 42,8 mm\n• Pickup 3x V-Mod II single-coil (SSS)\n• Selettore 5 posizioni + push-push che aggiunge il pickup al manico\n• Tremolo sincronizzato a 2 punti con blocco in acciaio\n• Custodia rigida Deluxe inclusa",
            "market": "• Nuova: circa 2.000-2.200 € in Europa\n• Usata: 1.300-1.700 € secondo condizioni e colore\n• Tiene molto bene il valore: è una delle Strato USA più richieste sull'usato",
            "pros": "• Versatilità totale, dal clean al rock\n• Manico comodissimo e accesso ai tasti alti migliorato\n• Accordatura stabile anche usando il tremolo\n• Ottima rivendibilità",
            "cons": "• Prezzo importante\n• I V-Mod II sono moderni, non 'vintage': chi cerca il chime anni '60 può preferire altro\n• Peso non indifferente su alcuni esemplari in ontano",
            "artists": "• La Stratocaster in generale è legata a Jimi Hendrix, Eric Clapton, David Gilmour e John Mayer\n• I modelli American Professional sono molto usati da turnisti e session player",
            "curiosity": "• Il push-push sul tono aggiunge il pickup al manico nelle posizioni 1 e 2: due suoni extra senza forare il pickguard\n• Le versioni in pino tostato sono più leggere e risonanti",
            "sources": [
                {"label": "Fender - pagina ufficiale", "url": "https://at.fender.com/en/products/american-professional-ii-stratocaster"},
                {"label": "Guitar World - presentazione serie", "url": "https://www.guitarworld.com/news/fender-unveils-all-new-flagship-american-professional-ii-series"},
                {"label": "The Guitar Spot - scheda e prezzo", "url": "https://theguitarspot.net/product/american-professional-ii-stratocaster-3/"},
            ],
        },
    },
    {
        "aliases": ["gibson les paul standard 50s", "les paul standard 50s", "les paul standard '50s", "lp standard 50s"],
        "data": {
            "title": "Gibson Les Paul Standard '50s",
            "summary": "La Les Paul Standard riportata alle specifiche anni '50: corpo in mogano senza alleggerimenti, top in acero, manico Vintage '50s e pickup Burstbucker 1/2. Suono pieno e sustain infinito, ma peso da tenere in considerazione.",
            "history": "• Rilanciata nel 2019 con il ritorno alle specifiche originali\n• Prodotta a Nashville, USA\n• Prende come riferimento la Standard del 1958-60\n• Prezzo di listino 2024-25: 2.799 $",
            "specs": "• Corpo in mogano, top in acero (figured o plain)\n• Manico in mogano, profilo Vintage '50s\n• Tastiera in palissandro, raggio 12\", 22 tasti medium jumbo\n• Scala 24,75\" (628,65 mm)\n• Capotasto Graph Tech 43,05 mm\n• Pickup Burstbucker 1 (manico) e 2 (ponte), Alnico II\n• Elettronica hand-wired con condensatori Orange Drop\n• Ponte ABR-1 Tune-O-Matic + Stop Bar in alluminio\n• Meccaniche Vintage Deluxe\n• Custodia rigida inclusa",
            "market": "• Nuova: 2.799 $ / circa 2.500-2.800 €\n• Usata: 2.000-2.400 € secondo condizioni\n• Colori custom e top fiammati valgono di più",
            "pros": "• Tono Les Paul classico, pieno e con grande sustain\n• Nessun alleggerimento: risonanza e peso 'veri'\n• Elettronica di qualità già di serie\n• Finitura nitrocellulosa elegante",
            "cons": "• Peso elevato (spesso oltre 4 kg)\n• Manico '50s grosso: non per tutte le mani\n• Rifiniture da controllare sempre dal vivo\n• Prezzo alto",
            "artists": "• La Les Paul è legata a Slash, Jimmy Page, Peter Green e Duane Allman\n• Modello simbolo dell'hard rock e del blues rock",
            "curiosity": "• '50s si riferisce al profilo del manico e ai pickup, non a una riedizione fedele di un singolo anno\n• Il top in acero è fissato al mogano: da qui il sustain tipico",
            "sources": [
                {"label": "Gibson - pagina ufficiale", "url": "https://www.gibson.com/en-eu/products/gibson-les-paul-standard-50s-figured-top-heritage-cherry-sunburst"},
                {"label": "Andertons - specifiche e prezzo", "url": "https://www.andertons.co.uk/gibson-les-paul-standard-50s-tobacco-burst-plps500tonh1-1"},
                {"label": "guitarguitar - scheda e recensioni", "url": "https://www.guitarguitar.co.uk/product/190319340845008-15724451--gibson-les-paul-standard-50s-tobacco-burst-227130318"},
            ],
        },
    },
    {
        "aliases": ["fender player stratocaster", "player strat", "stratocaster player"],
        "data": {
            "title": "Fender Player Stratocaster",
            "summary": "La Stratocaster 'serie Player' è la porta d'ingresso ufficiale al mondo Fender: costruzione messicana, ontano, pickup Alnico V e tremolo a 2 punti a un prezzo ragionevole.",
            "history": "• Introdotta nel 2018, sostituisce la Standard MIM\n• Prodotta a Ensenada, Messico\n• È la Fender più venduta della fascia media\n• Prezzo indicativo 2024-25: 700-850 €",
            "specs": "• Corpo in ontano, finitura gloss polyester\n• Manico in acero, profilo Modern \"C\"\n• Tastiera 9,5\", 22 tasti medium jumbo\n• Capotasto sintetico 42 mm\n• Pickup 3x Player Series Alnico V single-coil\n• Selettore 5 posizioni\n• Tremolo sincronizzato a 2 punti con saddles in acciaio piegato\n• Meccaniche cast/sealed",
            "market": "• Nuova: 700-850 €\n• Usata: 500-650 €\n• Ottima base per upgrade (pickup, ponte, meccaniche)",
            "pros": "• Rapporto qualità/prezzo eccellente\n• Suono Stratocaster autentico\n• Manico comodo per tutti i generi\n• Facile da rivendere",
            "cons": "• Setup di fabbrica a volte da sistemare\n• Elettronica e meccaniche basiche\n• Nessuna custodia inclusa\n• Finiture non sempre perfette",
            "artists": "• Usata da tantissimi principianti e semi-professionisti\n• Il formato Stratocaster è associato a generazioni di chitarristi rock e blues",
            "curiosity": "• La targhetta a 4 viti con la 'F' aiuta a riconoscerla\n• È la base preferita da chi vuole personalizzare una Strato senza spendere troppo",
            "sources": [
                {"label": "Willcutt Guitars - specifiche complete", "url": "https://willcuttguitars.com/products/fender-player-series-stratocaster-3-color-sunburst-535"},
                {"label": "Knight Music - scheda tecnica", "url": "https://knightmusic.com/product/player-stratocaster-3-color-sunburst/"},
            ],
        },
    },
    {
        "aliases": ["yamaha f310", "f310"],
        "data": {
            "title": "Yamaha F310",
            "summary": "Acustica entry-level tra le più vendute al mondo: dreadnought con top in abete, tastiera in palissandro e una reputazione di grande robustezza. Ideale per iniziare o come seconda chitarra da battaglia.",
            "history": "• Fa parte della serie F di Yamaha, in produzione da decenni\n• Esemplari realizzati in Indonesia o India secondo il mercato\n• È la classica 'prima acustica' consigliata dai negozianti",
            "specs": "• Corpo Traditional Western / dreadnought\n• Top in abete (spruce)\n• Fondo e fasce in legno locale\n• Tastiera e ponte in palissandro\n• Scala 634 mm, 20 tasti\n• Capotasto 43 mm\n• Profondità corpo 96-116 mm\n• Meccaniche coperte cromate\n• Finitura top gloss, manico opaco",
            "market": "• Nuova: 130-180 €\n• Usata: 60-110 €\n• Spesso venduta in kit con custodia morbida",
            "pros": "• Prezzo molto basso\n• Costruzione solida e affidabile\n• Suono equilibrato per il prezzo\n• Perfetta per imparare",
            "cons": "• Legni laminati, non massello\n• Nessun pickup o elettronica\n• Setup e corde di serie da migliorare\n• Volume e proiezione limitati rispetto a una massello",
            "artists": "• Non è una chitarra da palco professionale, ma è diffusissima tra studenti e cantautori alle prime armi",
            "curiosity": "• Il corpo leggermente più sottile e la scala ridotta la rendono comoda anche a chi ha le mani piccole\n• Yamaha controlla la qualità in serie molto alta per questa fascia di prezzo",
            "sources": [
                {"label": "Yamaha Music Store - specifiche", "url": "https://yamahamusicstore.in/f310-natural-acoustic-guitar.html"},
                {"label": "guitarguitar - scheda e prezzo", "url": "https://www.guitarguitar.co.uk/product/06102513005018--yamaha-f310"},
            ],
        },
    },
    {
        "aliases": ["prs se custom 24", "se custom 24"],
        "data": {
            "title": "PRS SE Custom 24",
            "summary": "La versione accessibile della Custom 24: 24 tasti, scala 25\", manico Wide Thin e pickup 85/15 \"S\" con coil tap. Una delle chitarre più versatili nella fascia media.",
            "history": "• La SE Custom 24 è il modello SE più venduto di PRS\n• Prodotte in Indonesia (Cor-Tek) sotto licenza PRS\n• Riprendono la Custom 24 americana del 1985\n• Prezzo 2024-25: 849-949 $",
            "specs": "• Corpo in mogano con top in acero (talvolta impiallacciatura fiammata)\n• Manico in acero, profilo Wide Thin, incollato\n• Tastiera in palissandro, raggio 10\", 24 tasti medium jumbo\n• Scala 25\" (635 mm)\n• Pickup 2x 85/15 \"S\" humbucker\n• Controlli: volume, tono push/pull per coil tap, selettore 3 vie\n• Ponte tremolo PRS progettato\n• Meccaniche PRS\n• Borsa morbida inclusa (non sempre)",
            "market": "• Nuova: 849-949 $ / circa 900-1.000 €\n• Usata: 550-750 €\n• Top fiammati ed edizioni limitate valgono qualcosa in più",
            "pros": "• Grande versatilità: humbucker e single-coil\n• Manico veloce e comodo\n• Qualità costruttiva alta per il prezzo\n• Estetica premium",
            "cons": "• I pickup SE sono un gradino sotto ai Core\n• Tremolo non bloccante\n• Spesso venduta senza custodia rigida\n• Il raggio 10\" non piace a tutti",
            "artists": "• PRS è associata a Carlos Santana, Mark Tremonti e John Mayer\n• La SE Custom 24 è diffusa tra turnisti e band di cover",
            "curiosity": "• Il nome '24' indica il numero di tasti, non i pickup\n• Il coil tap si attiva tirando il tono: passi da humbucker a single-coil in un gesto",
            "sources": [
                {"label": "Sweetwater - scheda e prezzo", "url": "https://www.sweetwater.com/store/detail/SECU24CCBst--prs-se-custom-24-electric-guitar-charcoal-cherry-burst"},
                {"label": "Guitar Center - specifiche", "url": "https://www.guitarcenter.com/PRS/SE-Custom-24-Lefty-Electric-Guitar-Faded-Blue-Burst-1500000335631.gc"},
            ],
        },
    },
    {
        "aliases": ["epiphone les paul standard 60s", "les paul standard 60s", "epiphone les paul standard 60"],
        "data": {
            "title": "Epiphone Les Paul Standard '60s",
            "summary": "La Les Paul 'Inspired by Gibson' con specifiche anni '60: manico SlimTaper C, pickup ProBucker e hardware LockTone. Il look e il suono Les Paul a una frazione del prezzo Gibson.",
            "history": "• Rilanciata nel 2020 nella collezione Inspired by Gibson\n• Prodotta in Cina\n• Ispirata alla Les Paul Standard del 1960\n• Prezzo 2024-25: 649-699 $",
            "specs": "• Corpo in mogano con top in acero fiammato AA\n• Manico in mogano, profilo SlimTaper '60s C, incollato\n• Tastiera in alloro indiano, raggio 12\", 22 tasti medium jumbo\n• Scala 24,75\" (629 mm)\n• Capotasto Graph Tech 43 mm\n• Pickup ProBucker 2 (manico) e 3 (ponte), Alnico II\n• Ponte LockTone ABR Tune-O-Matic + Stop Bar\n• Meccaniche Grover Rotomatic 18:1\n• Finitura gloss",
            "market": "• Nuova: 650-750 €\n• Usata: 450-580 €\n• Ottimo rapporto qualità/prezzo sull'usato",
            "pros": "• Prezzo accessibile\n• Pickup ProBucker credibili\n• Hardware affidabile (Grover, LockTone)\n• Estetica Les Paul classica",
            "cons": "• Nessun coil split\n• Peso comunque importante\n• Tastiera in alloro, non palissandro\n• Controllo qualità da verificare",
            "artists": "• La Les Paul è il modello di Slash, Jimmy Page e Peter Green\n• L'Epiphone è la scelta tipica di chi vuole quel suono spendendo meno",
            "curiosity": "• '60s' si riferisce al profilo del manico più sottile rispetto alla '50s\n• Il nome ProBucker richiama i pickup PAF originali",
            "sources": [
                {"label": "Music Store - scheda completa", "url": "https://www.musicstore.com/en_US/USD/Epiphone-Les-Paul-Standard-60s-Iced-Tea/art-GIT0051910-000"},
                {"label": "Guitar Center - specifiche", "url": "https://www.guitarcenter.com/Epiphone/Les-Paul-Standard-60s-Electric-Guitar-Bourbon-Burst-1500000313853.gc"},
                {"label": "Thomann - specifiche", "url": "https://www.thomann.co.uk/epiphone_les_paul_standard_60s_ebony_634376.htm"},
            ],
        },
    },
    {
        "aliases": ["squier affinity stratocaster", "affinity strat", "squier affinity strat"],
        "data": {
            "title": "Squier Affinity Series Stratocaster",
            "summary": "La Stratocaster più economica del mondo Fender: corpo in pioppo leggero, tre single-coil ceramici e ponte a 2 punti. Una porta d'ingresso onesta al mondo Strat.",
            "history": "• Fa parte della serie Affinity di Squier, marchio entry-level Fender\n• Prodotta in Indonesia o Cina secondo il periodo\n• Prezzo 2024-25: 259-320 €",
            "specs": "• Corpo in pioppo, finitura gloss poliuretanica\n• Manico in acero, profilo \"C\" sottile\n• Tastiera 9,5\", 21 tasti medium jumbo\n• Capotasto sintetico 42 mm\n• Pickup 3x single-coil ceramici Squier\n• Selettore 5 posizioni\n• Tremolo sincronizzato a 2 punti con saddles a blocco\n• Meccaniche sealed die-cast",
            "market": "• Nuova: 259-320 €\n• Usata: 150-220 €\n• Spesso venduta in pacchetti con amplificatore",
            "pros": "• Prezzo molto basso\n• Corpo leggero e comodo\n• Suono Strat per iniziare\n• Facile da modificare",
            "cons": "• 21 tasti invece di 22\n• Pickup ceramici meno raffinati\n• Setup e accordatura da controllare\n• Nessuna custodia inclusa",
            "artists": "• È la chitarra di tantissimi principianti\n• Il formato Stratocaster resta il più riconoscibile del rock",
            "curiosity": "• 'Affinity' indica la linea economica, non un tipo di suono\n• Le meccaniche sealed con alberino sdoppiato facilitano il cambio corde",
            "sources": [
                {"label": "Fender - pagina ufficiale", "url": "https://es.fender.com/en/products/affinity-series-stratocaster"},
                {"label": "Dave's Guitar Shop - specifiche e prezzo", "url": "https://www.davesguitar.com/products/affinity-series-stratocaster-3-color-sunburst-w-indian-laurel"},
            ],
        },
    },
    {
        "aliases": ["ibanez rg550", "rg550", "ibanez genesis rg550"],
        "data": {
            "title": "Ibanez RG550 Genesis Collection",
            "summary": "La riedizione giapponese della RG550 del 1987: manico Super Wizard, 24 tasti jumbo, pickup V7/S1/V8 e ponte Edge. Una macchina da shred rimasta fedele all'originale.",
            "history": "• La RG550 originale debutta nel 1987\n• La Genesis Collection la ripropone dal 2017\n• Prodotta in Giappone (Fujigen)\n• Prezzo 2024-25: 999-1.149 $ / 1.000-1.200 €",
            "specs": "• Corpo in basswood\n• Manico Super Wizard 5 pezzi acero/noce, bolt-on\n• Tastiera in acero, raggio 430 mm, 24 tasti jumbo\n• Scala 648 mm (25,5\")\n• Capotasto bloccante 43 mm\n• Pickup V7 (manico), S1 (centro), V8 (ponte), HSH\n• Ponte Ibanez Edge\n• Meccaniche Gotoh\n• Configurazione HSH passiva",
            "market": "• Nuova: 1.000-1.200 €\n• Usata: 700-900 €\n• Le versioni Genesis giapponesi tengono bene il valore",
            "pros": "• Manico ultraveloce\n• Ponte Edge stabile e preciso\n• Costruzione giapponese\n• Tono HSH versatile",
            "cons": "• Pickup di serie datati\n• Manico sottile non per tutti\n• Nessuna custodia inclusa\n• Estetica anni '80 molto caratterizzata",
            "artists": "• La RG è legata a Steve Vai e Joe Satriani (che hanno però modelli signature)\n• È la chitarra simbolo dell'heavy metal strumentale",
            "curiosity": "• Il manico Super Wizard è spesso 17 mm al primo tasto: tra i più sottili di serie\n• Il ponte Edge è un progetto originale Ibanez, non un Floyd Rose",
            "sources": [
                {"label": "Ibanez - pagina ufficiale", "url": "https://www.ibanez.com/usa/products/detail/rg550_00_04.html"},
                {"label": "Andertons - specifiche", "url": "https://www.andertons.co.uk/ibanez-genesis-collection-rg-ultra-thin-super-wizard-neck-edge-trem-electric-blue/"},
                {"label": "Music Store - scheda", "url": "https://www.musicstore.com/en_HU/HUF/Ibanez-Genesis-RG550-WHF-White-Flat/art-GIT0065461-000"},
            ],
        },
    },
]

RESEARCH_FIELDS = [
    ("summary", "Panoramica"),
    ("history", "Storia & produzione"),
    ("specs", "Specifiche ufficiali"),
    ("market", "Mercato & prezzo"),
    ("pros", "Punti di forza"),
    ("cons", "Da valutare"),
    ("artists", "Chitarristi & contesto"),
    ("curiosity", "Lo sapevi?"),
]


def _norm_text(value):
    """Normalizza testo per confrontare marca/modello (minuscole, senza accenti)."""
    s = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return " ".join(s.split())


def normalize_research(value):
    """Ripulisce e uniforma la scheda di ricerca salvata sulla chitarra."""
    if not isinstance(value, dict):
        return {}
    out = {"title": _ai_text(value.get("title"))}
    for key, _label in RESEARCH_FIELDS:
        out[key] = _ai_text(value.get(key))
    out["updated"] = str(value.get("updated", "") or "").strip()
    out["author"] = str(value.get("author", "") or "Ricerca web IA").strip()
    sources = []
    for src in value.get("sources") or []:
        if isinstance(src, dict):
            url = str(src.get("url", "") or "").strip()
            label = str(src.get("label", "") or "").strip() or url
        else:
            url = str(src or "").strip()
            label = url
        if url:
            sources.append({"label": label, "url": url})
    out["sources"] = sources
    if not any(out[k] for k, _label in RESEARCH_FIELDS):
        return {}
    return out


def find_research(brand, model):
    """Cerca nell'archivio la scheda che corrisponde a marca + modello."""
    key_words = set(_norm_text(f"{brand} {model}").split())
    if not key_words:
        return {}
    best, best_score = {}, -1
    for entry in RESEARCH_DB:
        for alias in entry.get("aliases", []):
            tokens = _norm_text(alias).split()
            if tokens and all(tok in key_words for tok in tokens):
                score = len(tokens) * 10 + len(" ".join(tokens))
                if score > best_score:
                    best, best_score = entry.get("data", {}), score
    if not best:
        return {}
    data = normalize_research(best)
    data["updated"] = data.get("updated") or datetime.now().strftime("%Y-%m-%d")
    return data


def research_links(brand, model):
    """Link di ricerca da aprire nel browser (l'app resta offline)."""
    q = quote_plus(f"{brand} {model}".strip())
    return [
        ("🌐 Cerca su Google", f"https://www.google.com/search?q={q}+specifiche+prezzo"),
        ("▶️ Recensioni YouTube", f"https://www.youtube.com/results?search_query={q}+review"),
        ("🛒 Prezzi su Reverb", f"https://reverb.com/marketplace?query={q}"),
        ("📖 Wikipedia", f"https://it.wikipedia.org/w/index.php?search={q}"),
    ]


def _safe_url(url):
    u = str(url or "").strip()
    return u if u.lower().startswith(("http://", "https://")) else ""


def _research_par(value):
    lines = html_escape(str(value or "")).split("\n")
    out = []
    for line in lines:
        cls = "wr-li" if line.strip().startswith("•") else "wr-ln"
        out.append(f'<span class="{cls}">{line}</span>')
    return "".join(out)


def research_html(research, brand, model):
    """Costruisce la scheda di ricerca formattata (HTML sicuro)."""
    if not research:
        return ""
    title = research.get("title") or f"{brand} {model}"
    updated = research.get("updated") or "—"
    parts = [
        '<div class="wr-head">'
        '<div class="wr-head-row"><span class="wr-badge">🔎 RICERCA WEB IA</span>'
        f'<span class="wr-updated">Aggiornata il {html_escape(str(updated))}</span></div>'
        f'<div class="wr-title">{html_escape(str(title))}</div>'
        '</div>'
    ]
    if research.get("summary"):
        parts.append(f'<p class="wr-lead">{_research_par(research["summary"])}</p>')
    cells = []
    for key, label in RESEARCH_FIELDS:
        if key == "summary":
            continue
        val = research.get(key)
        if val:
            cells.append(f'<div class="wr-block"><h5>{label}</h5><p>{_research_par(val)}</p></div>')
    if cells:
        parts.append('<div class="wr-grid">' + "".join(cells) + '</div>')
    sources = research.get("sources") or []
    if sources:
        links = []
        for s in sources:
            url = _safe_url(s.get("url"))
            if not url:
                continue
            label = s.get("label") or url
            links.append(
                f'<a href="{html_escape(url, quote=True)}" target="_blank" rel="noopener">{html_escape(str(label))}</a>'
            )
        if links:
            parts.append('<div class="wr-sources"><span>FONTI</span>' + "".join(links) + '</div>')
    parts.append('<div class="wr-note">Scheda salvata nel tuo file locale · l\'app non si collega a internet</div>')
    return "".join(parts)


def update_guitar_research(guitar_id, research):
    """Salva la scheda di ricerca sulla chitarra indicata."""
    guitars_db = st.session_state.db.get("guitars", [])
    for item in guitars_db:
        if str(item.get("id")) == str(guitar_id):
            item["webResearch"] = research
            break
    save_data(st.session_state.db)
    st.session_state[f"wr_ver_{guitar_id}"] = int(st.session_state.get(f"wr_ver_{guitar_id}", 0)) + 1


def _research_flash(guitar_id, message, ok=True):
    st.session_state[f"wr_flash_{guitar_id}"] = ("ok" if ok else "err", message)
    st.session_state["wr_global_msg"] = message
    try:
        st.toast(message, icon="✅" if ok else "⚠️")
    except Exception:
        pass

# ─── Ricerca automatica online (Google AI Studio / Gemini) ───
AI_CONFIG_FILE = "ai_config.json"
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-pro"]
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def load_ai_config():
    """Legge la configurazione locale della ricerca automatica."""
    try:
        with open(AI_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except Exception:
        return {}


def save_ai_config(cfg):
    """Salva la configurazione in un file separato (non incluso nei backup)."""
    try:
        with open(AI_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg if isinstance(cfg, dict) else {}, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


def _research_prompt(brand, model, year=""):
    anno = f" (anno {year})" if str(year or "").strip() else ""
    return (
        f"Sei un esperto di chitarre. Cerca sul web informazioni aggiornate e verificabili sul modello "
        f"'{brand} {model}'{anno}.\n"
        "Rispondi SOLO con un oggetto JSON valido, senza testo prima o dopo e senza blocchi di codice, "
        "in italiano, con esattamente queste chiavi: \"title\", \"summary\", \"history\", \"specs\", "
        "\"market\", \"pros\", \"cons\", \"artists\", \"curiosity\", \"sources\".\n"
        "Tutti i campi tranne sources devono essere stringhe di testo (non oggetti).\n"
        "Regole:\n"
        "- summary: 2-3 frasi di presentazione del modello.\n"
        "- history: massimo 5 righe, ognuna inizia con '• ' (anni di produzione, stabilimento, prezzo di listino).\n"
        "- specs: massimo 10 righe con '• ' (corpo, manico, tastiera, pickup, ponte, scala, tasti, capotasto, elettronica, custodia).\n"
        "- market: massimo 4 righe con '• ' con prezzo nuovo e usato in euro e dollari, a intervallo.\n"
        "- pros: massimo 4 righe con '• '.\n"
        "- cons: massimo 4 righe con '• '.\n"
        "- artists: massimo 2 righe con '• '.\n"
        "- curiosity: massimo 2 righe con '• '.\n"
        "- sources: array di 2-4 oggetti {\"label\": \"nome del sito\", \"url\": \"https://...\"} "
        "solo di pagine che hai davvero consultato (sito ufficiale, rivenditori, riviste). Solo URL http o https.\n"
        "Se un dato non è certo, lascia la stringa vuota: non inventare nulla. "
        "Scrivi i numeri e i modelli esatti, senza abbreviazioni inventate."
    )


def _ai_text(value):
    """Converte un valore della risposta IA in testo leggibile (dict e liste compresi)."""
    if isinstance(value, dict):
        if set(value.keys()) <= {"text", "value"}:
            return str(value.get("text") or value.get("value") or "").strip()
        lines = []
        for k, v in value.items():
            sub = _ai_text(v).replace("\n", " ").strip()
            if sub:
                lines.append(f"• {str(k).strip()}: {sub}")
        return "\n".join(lines)
    if isinstance(value, (list, tuple)):
        lines = []
        for item in value:
            if isinstance(item, dict):
                item = item.get("text") or item.get("value") or _ai_text(item)
            line = str(item or "").strip()
            if line:
                lines.append(line if line.startswith("•") else "• " + line)
        return "\n".join(lines)
    return str(value or "").strip()


def _parse_ai_payload(raw):
    """Estrae il JSON dalla risposta del modello (anche con ``` di contorno)."""
    text = str(raw or "").strip()
    if not text:
        return None
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text).strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except Exception:
        pass
    i, j = text.find("{"), text.rfind("}")
    if i >= 0 and j > i:
        try:
            data = json.loads(text[i:j + 1])
            return data if isinstance(data, dict) else None
        except Exception:
            return None
    return None


def _ai_sources(raw_sources, grounding_chunks):
    """Unisce le fonti indicate dal modello con quelle della ricerca Google."""
    out, seen = [], set()
    for src in raw_sources or []:
        if isinstance(src, dict):
            url = str(src.get("url") or src.get("uri") or "").strip()
            label = str(src.get("label") or src.get("title") or "").strip()
        else:
            url = str(src or "").strip()
            label = ""
        url = _safe_url(url)
        if url and url not in seen:
            seen.add(url)
            out.append({"label": label or url, "url": url})
    for chunk in grounding_chunks or []:
        web = (chunk or {}).get("web") or {}
        url = _safe_url(web.get("uri"))
        if url and url not in seen:
            seen.add(url)
            out.append({"label": str(web.get("title") or url).strip(), "url": url})
    return out[:6]


def gemini_research(api_key, model, brand, guitar_model, year=""):
    """Cerca sul web con Gemini + Google Search. Restituisce (scheda, errore)."""
    if requests is None:
        return {}, "Manca la libreria 'requests': aggiorna Streamlit con 'pip install --upgrade streamlit'."
    key = str(api_key or "").strip().strip('"').strip("'")
    if not key:
        return {}, "Inserisci la chiave API nella barra laterale (sezione Ricerca automatica IA)."
    model = (model or GEMINI_MODELS[0]).strip()
    url = GEMINI_ENDPOINT.format(model=model)
    headers = {"Content-Type": "application/json", "x-goog-api-key": key}
    payload = {
        "contents": [{"role": "user", "parts": [{"text": _research_prompt(brand, guitar_model, year)}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 8192},
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=90)
    except Exception:
        return {}, "Nessuna connessione a internet (o server Google non raggiungibile). Controlla la rete e riprova."

    if resp.status_code != 200:
        msg = ""
        try:
            msg = str(((resp.json() or {}).get("error") or {}).get("message") or "")
        except Exception:
            msg = ""
        if resp.status_code in (401, 403):
            return {}, "Chiave API non valida o non abilitata. Copiala di nuovo da Google AI Studio."
        if resp.status_code == 404:
            return {}, f"Il modello '{model}' non è disponibile con questa chiave. Scegline un altro nella barra laterale."
        if resp.status_code == 429:
            return {}, "Limite gratuito raggiunto per oggi. Riprova più tardi o domani."
        if resp.status_code == 400:
            return {}, "La richiesta non è valida: controlla il nome del modello nelle impostazioni IA."
        if resp.status_code >= 500:
            return {}, "Il servizio Google non risponde in questo momento. Riprova tra qualche minuto."
        return {}, f"Ricerca non riuscita (codice {resp.status_code})." + (f" Dettaglio: {msg[:160]}" if msg else "")

    try:
        data = resp.json()
    except Exception:
        return {}, "Risposta non leggibile dal servizio IA. Riprova."
    if isinstance(data, dict) and data.get("error"):
        return {}, "Il servizio IA ha restituito un errore. Riprova."

    candidates = data.get("candidates") or []
    if not candidates:
        return {}, "L'IA non ha restituito risultati. Prova a essere più specifico con marca e modello."
    cand = candidates[0] or {}
    parts = (cand.get("content") or {}).get("parts") or []
    raw_text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
    if not raw_text:
        return {}, "La risposta è vuota o bloccata. Riprova con un altro modello o riformula la richiesta."

    parsed = _parse_ai_payload(raw_text)
    if parsed is None:
        # Fallback: salva almeno il testo come panoramica, senza perdere la ricerca
        research = normalize_research({
            "title": f"{brand} {guitar_model}".strip(),
            "summary": re.sub(r"\s+", " ", raw_text)[:1500],
            "sources": _ai_sources([], (cand.get("groundingMetadata") or {}).get("groundingChunks")),
            "updated": datetime.now().strftime("%Y-%m-%d"),
            "author": "Gemini + Google Search",
        })
        return research, "" if research else "La risposta non era nel formato atteso. Riprova."

    grounding = (cand.get("groundingMetadata") or {}).get("groundingChunks") or []
    raw_sources = parsed.get("sources") or parsed.get("fonti") or []
    research = normalize_research({
        "title": _ai_text(parsed.get("title")) or f"{brand} {guitar_model}".strip(),
        "summary": _ai_text(parsed.get("summary") or parsed.get("panoramica")),
        "history": _ai_text(parsed.get("history") or parsed.get("storia")),
        "specs": _ai_text(parsed.get("specs") or parsed.get("specifiche")),
        "market": _ai_text(parsed.get("market") or parsed.get("mercato")),
        "pros": _ai_text(parsed.get("pros") or parsed.get("punti_di_forza")),
        "cons": _ai_text(parsed.get("cons") or parsed.get("contro")),
        "artists": _ai_text(parsed.get("artists") or parsed.get("chitarristi")),
        "curiosity": _ai_text(parsed.get("curiosity") or parsed.get("curiosita")),
        "sources": _ai_sources(raw_sources, grounding),
        "updated": datetime.now().strftime("%Y-%m-%d"),
        "author": "Gemini + Google Search",
    })
    if not research:
        return {}, "Non ho trovato dati sufficienti per questo modello. Prova a scrivere marca e modello in modo più completo."
    return research, ""


# ─── Gestione Dati con Migrazione Legacy ───
def load_data():
    if not os.path.exists(DB_FILE):
        payload = normalize_ids({"guitars": [dict(g) for g in DEFAULT_GUITARS],
                                 "wishlist": list(DEFAULT_WISHLIST),
                                 "gear": list(DEFAULT_GEAR)})
        save_data(payload)
        return payload
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, list):
            for g in raw:
                if "category" not in g: g["category"] = "Elettrica"
                if "maintenanceLog" not in g: g["maintenanceLog"] = []
            payload = normalize_ids({"guitars": raw, "wishlist": [], "gear": []})
            save_data(payload)
            return payload
        if "guitars" not in raw: raw["guitars"] = []
        if "wishlist" not in raw: raw["wishlist"] = []
        if "gear" not in raw: raw["gear"] = []
        for g in raw["guitars"]:
            if "category" not in g: g["category"] = "Elettrica"
            if "maintenanceLog" not in g: g["maintenanceLog"] = []
        for w in raw.get("wishlist", []):
            if "imagePath" not in w: w["imagePath"] = ""
            if "gearType" not in w: w["gearType"] = "Chitarra"
        raw["gear"] = [migrate_gear_item(x) for x in raw.get("gear", [])]
        return normalize_ids(raw)
    except Exception:
        return normalize_ids({"guitars": [dict(g) for g in DEFAULT_GUITARS],
                              "wishlist": [], "gear": []})

def migrate_gear_item(x):
    """Garantisce che ogni pezzo di attrezzatura abbia tutti i campi previsti."""
    if "type" not in x or x.get("type") not in GEAR_TYPES:
        x["type"] = "Pedale"
    for k, v in [("brand", ""), ("model", ""), ("year", ""), ("serialNumber", ""),
                 ("condition", "Ottimo"), ("purchaseDate", ""), ("pricePaid", 0),
                 ("marketValue", 0), ("technology", ""), ("wattage", ""),
                 ("effectType", ""), ("trueBypass", ""), ("notes", ""), ("imagePath", ""),
                 ("location", "")]:
        if k not in x: x[k] = v
    if "maintenanceLog" not in x: x["maintenanceLog"] = []
    return x

def save_data(payload):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=4, ensure_ascii=False)

def save_image(uploaded_file, item_id, prefix=""):
    if uploaded_file is not None:
        file_ext = uploaded_file.name.split(".")[-1]
        filename = f"{prefix}{item_id}.{file_ext}"
        file_path = os.path.join(UPLOAD_DIR, filename)
        img = Image.open(uploaded_file)
        img.thumbnail((1200, 1200))
        img.save(file_path)
        return file_path
    return ""

def normalize_ids(payload):
    """Garantisce un id univoco a ogni elemento (evita errori di chiavi duplicate
    dopo un ripristino da backup con id mancanti o ripetuti)."""
    seen = set()
    for key, prefix in (("guitars", "g"), ("wishlist", "w"), ("gear", "a")):
        items = payload.get(key) or []
        if not isinstance(items, list):
            items = []
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                items[i] = {}
                item = items[i]
            iid = str(item.get("id") or "").strip()
            if (not iid) or (iid in seen):
                iid = f"{prefix}-{int(datetime.now().timestamp())}-{i}"
            seen.add(iid)
            item["id"] = iid
            if "imagePath" not in item:
                item["imagePath"] = ""
            if "maintenanceLog" not in item:
                item["maintenanceLog"] = []
            if key == "guitars":
                item["webResearch"] = normalize_research(item.get("webResearch"))
        payload[key] = items
    return payload

# Inizializzazione Session State
if "db" not in st.session_state:
    st.session_state.db = load_data()
if "show_form" not in st.session_state:
    st.session_state.show_form = False
if "editing_guitar_id" not in st.session_state:
    st.session_state.editing_guitar_id = None
if "show_wishlist_form" not in st.session_state:
    st.session_state.show_wishlist_form = False
if "editing_wish_id" not in st.session_state:
    st.session_state.editing_wish_id = None
if "show_gear_form" not in st.session_state:
    st.session_state.show_gear_form = False
if "editing_gear_id" not in st.session_state:
    st.session_state.editing_gear_id = None
if "gear_sel_type" not in st.session_state:
    st.session_state.gear_sel_type = "Amplificatore"

def get_guitars():
    return st.session_state.db.get("guitars", [])

def get_wishlist():
    return st.session_state.db.get("wishlist", [])

def get_gear():
    return st.session_state.db.get("gear", [])

def set_guitars(glist):
    st.session_state.db["guitars"] = glist
    save_data(st.session_state.db)

def set_wishlist(wlist):
    st.session_state.db["wishlist"] = wlist
    save_data(st.session_state.db)

def set_gear(glist):
    st.session_state.db["gear"] = glist
    save_data(st.session_state.db)

# ═══════════════════════════════════════════════════════════
#  UTILITÀ
# ═══════════════════════════════════════════════════════════
CATEGORY_COLORS = {
    "Elettrica": "#C0C0C0",
    "Acustica": "#D2691E",
    "Classica": "#CD853F",
    "Basso": "#4682B4",
    "Altro": "#808080"
}
CATEGORY_EMOJI = {
    "Elettrica": "⚡", "Acustica": "🎵", "Classica": "🎼", "Basso": "🎶", "Altro": "🎹"
}

def is_overdue(date_str, threshold=120):
    if not date_str:
        return True
    try:
        setup_date = datetime.strptime(date_str, "%Y-%m-%d")
        return (datetime.now() - setup_date).days > threshold
    except:
        return False

def days_since(date_str):
    if not date_str:
        return 999
    try:
        return (datetime.now() - datetime.strptime(date_str, "%Y-%m-%d")).days
    except:
        return 999

def maintenance_status(g):
    d = days_since(g.get("lastSetup"))
    if d > 120:
        return "overdue", d
    elif d > 90:
        return "warning", d
    return "ok", d

def fmt_currency(v):
    return f"€ {int(v):,}"

# ══════════════════════════════════════════════════════════
#  FOTO — RISOLUZIONE PERCORSI (robusta dopo un ripristino)
# ══════════════════════════════════════════════════════════
def resolve_image_path(ip):
    """Trova la foto anche se il percorso salvato nel backup non combacia."""
    if not ip:
        return ""
    ip = str(ip).replace("\\", "/")
    base = os.path.basename(ip)
    for cand in (ip, os.path.join(UPLOAD_DIR, base), base):
        try:
            if cand and os.path.exists(cand):
                return cand
        except Exception:
            continue
    return ""

# ══════════════════════════════════════════════════════════
#  FOTO CON LENTE DINAMICA
#  Il cerchio della lente segue il mouse e mostra il dettaglio
#  al 100% (pixel reali della foto) nel punto puntato.
# ══════════════════════════════════════════════════════════
@st.cache_data(show_spinner=False, max_entries=120)
def _foto_base64(path, mtime, max_px=1600, quality=86):
    """Legge la foto (raddrizzando l'orientamento della fotocamera) e la
    prepara per la visualizzazione dentro la lente."""
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            w, h = im.size
            lato = max(w, h)
            if lato > max_px:
                k = max_px / float(lato)
                im = im.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=quality, optimize=True)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ""


_FOTO_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  html,body{margin:0;padding:0;background:transparent;overflow:hidden;}
  *{box-sizing:border-box;}
  #wrap{position:relative;width:100%;height:__H__px;background:#0b0b0b;border-radius:6px;
        overflow:hidden;display:flex;align-items:center;justify-content:center;}
  #ph{max-width:100%;max-height:100%;width:auto;height:auto;display:block;
      border-radius:6px;cursor:crosshair;transition:filter .22s ease;
      -webkit-user-select:none;user-select:none;-webkit-user-drag:none;}
  #wrap.on #ph{filter:brightness(.82) saturate(.95);}
  #lens{position:absolute;left:0;top:0;width:0;height:0;border-radius:50%;
        background-color:#000;background-repeat:no-repeat;opacity:0;pointer-events:none;
        border:2px solid rgba(201,169,110,.9);
        box-shadow:0 0 0 1px rgba(0,0,0,.75),0 16px 34px rgba(0,0,0,.7),
                   inset 0 0 26px rgba(0,0,0,.5);
        transition:opacity .16s ease;z-index:9;}
  #wrap.on #lens{opacity:1;}
  #hint{position:absolute;left:8px;bottom:8px;font:600 10px/1 Inter,Arial,sans-serif;
        letter-spacing:1.4px;color:rgba(245,240,232,.62);background:rgba(0,0,0,.5);
        padding:4px 8px;border-radius:10px;pointer-events:none;opacity:0;
        transition:opacity .2s ease;}
  #wrap.on #hint{opacity:1;}
</style>
</head>
<body>
<div id="wrap">
  <img id="ph" src="data:image/jpeg;base64,__B64__" alt=""/>
  <div id="lens"></div>
  <div id="hint">LENTE __LABEL__</div>
</div>
<script>
(function(){
  var wrap=document.getElementById('wrap');
  var img=document.getElementById('ph');
  var lens=document.getElementById('lens');
  var size=180, bgW=0, bgH=0, scale=1, ready=false;

  function prep(){
    if(!img.complete || !img.naturalWidth){ return; }
    var r=img.getBoundingClientRect();
    if(r.width<10 || r.height<10){ return; }
    scale=Math.max(img.naturalWidth/r.width, 2.0);
    bgW=r.width*scale; bgH=r.height*scale;
    size=Math.min(Math.max(110, Math.min(210, r.width*0.58, r.height*0.8)), r.width, r.height);
    lens.style.width=size+'px';
    lens.style.height=size+'px';
    lens.style.backgroundImage='url("'+img.src+'")';
    lens.style.backgroundSize=bgW+'px '+bgH+'px';
    ready=true;
  }

  function place(cx,cy){
    var r=img.getBoundingClientRect();
    if(!ready || !r.width){
      prep();
      r=img.getBoundingClientRect();
      if(!ready || !r.width){ return; }
    }
    var x=cx-r.left, y=cy-r.top;
    if(x<0 || y<0 || x>r.width || y>r.height){
      wrap.classList.remove('on');
      return;
    }
    var lx=Math.min(Math.max(x-size/2, 0), Math.max(0, r.width-size));
    var ly=Math.min(Math.max(y-size/2, 0), Math.max(0, r.height-size));
    var wr=wrap.getBoundingClientRect();
    lens.style.left=(r.left-wr.left+lx)+'px';
    lens.style.top=(r.top-wr.top+ly)+'px';
    /* il punto puntato resta al centro della lente (senza uscire dalla foto) */
    var bx=size/2-x*scale, by=size/2-y*scale;
    bx=Math.min(0, Math.max(size-bgW, bx));
    by=Math.min(0, Math.max(size-bgH, by));
    lens.style.backgroundPosition=bx+'px '+by+'px';
    wrap.classList.add('on');
  }

  function hide(){ wrap.classList.remove('on'); }

  img.addEventListener('load',prep);
  window.addEventListener('resize',function(){ ready=false; prep(); });
  document.addEventListener('mouseleave',hide);
  wrap.addEventListener('mouseenter',function(){ prep(); });
  wrap.addEventListener('mouseleave',hide);
  wrap.addEventListener('mousemove',function(e){ place(e.clientX,e.clientY); });
  wrap.addEventListener('touchstart',function(e){
    if(e.touches[0]){ place(e.touches[0].clientX,e.touches[0].clientY); }
  },{passive:true});
  wrap.addEventListener('touchmove',function(e){
    if(e.touches[0]){ place(e.touches[0].clientX,e.touches[0].clientY); e.preventDefault(); }
  },{passive:false});
  wrap.addEventListener('touchend',function(){
    setTimeout(function(){ wrap.classList.remove('on'); },1200);
  });
  if(img.complete){ prep(); }
})();
</script>
</body>
</html>"""


def _embed_html(html, height):
    """Inserisce il blocco HTML nella pagina (compatibile con le diverse
    versioni di Streamlit: usa il metodo più recente quando disponibile)."""
    try:
        st.iframe(html, height=int(height))
        return True
    except Exception:
        pass
    try:
        components.html(html, height=int(height))
        return True
    except Exception:
        return False


def foto_lente(path, height=200, label="100%"):
    """Mostra la foto con una vera lente dinamica: il cerchio segue il
    puntatore e ingrandisce il dettaglio mostrato al 100% (pixel reali).
    Restituisce False se la foto non è disponibile."""
    path = resolve_image_path(path)
    if not path:
        return False
    try:
        mtime = os.path.getmtime(path)
    except Exception:
        mtime = 0
    b64 = _foto_base64(path, mtime)
    if not b64:
        return False
    html = (_FOTO_TEMPLATE
            .replace("__B64__", b64)
            .replace("__H__", str(int(height)))
            .replace("__LABEL__", str(label)))
    return _embed_html(html, height)


# ══════════════════════════════════════════════════════════
#  IA — CONFRONTO INTELLIGENTE (tutto in locale, senza internet)
# ══════════════════════════════════════════════════════════
CONDITION_SCORE = {
    "Nuovo": 100, "Mint": 100, "Ottimo": 88, "Buono": 72,
    "Usurato": 55, "Relic / Usurato": 58, "Da riparare": 25, "Da restaurare": 25,
}
SPEC_FIELDS = ["body", "neckWood", "fretboard", "pickups", "hardware",
               "stringGauge", "serialNumber", "factory"]


def _clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


def _gain_pct(g):
    paid = float(g.get("pricePaid", 0) or 0)
    val = float(g.get("marketValue", 0) or 0)
    if paid <= 0:
        return 0.0
    return (val - paid) / paid * 100.0


def ai_profile(g):
    """Punteggi 0-100 su cui si basa il confronto IA."""
    gain = _gain_pct(g)
    d = days_since(g.get("lastSetup"))
    filled = sum(1 for f in SPEC_FIELDS if str(g.get(f, "") or "").strip())
    return {
        "invest": _clamp(50 + gain * 1.5),          # +33% -> 100
        "maint": _clamp(100 - d * 0.55),            # 0 gg -> 100, 180 gg -> 0
        "cond": _clamp(CONDITION_SCORE.get(g.get("condition", ""), 70)),
        "complete": _clamp(filled / len(SPEC_FIELDS) * 100),
        "gain": gain,
        "days": d,
        "filled": filled,
        "paid": float(g.get("pricePaid", 0) or 0),
        "value": float(g.get("marketValue", 0) or 0),
    }


def ai_compare(g1, g2):
    """Confronto automatico: punteggi, verdetto e consigli pratici."""
    p1, p2 = ai_profile(g1), ai_profile(g2)
    vmax = max(p1["value"], p2["value"], 1.0)
    p1["relative"] = p1["value"] / vmax * 100.0
    p2["relative"] = p2["value"] / vmax * 100.0

    weights = {"invest": 0.30, "maint": 0.25, "cond": 0.20,
               "relative": 0.15, "complete": 0.10}
    s1 = sum(p1[k] * w for k, w in weights.items())
    s2 = sum(p2[k] * w for k, w in weights.items())

    name1 = f"{g1.get('brand','')} {g1.get('model','')}".strip()
    name2 = f"{g2.get('brand','')} {g2.get('model','')}".strip()

    # ─── Verdetto discorsivo ───
    intro = []
    if abs(s1 - s2) < 2:
        intro.append(
            f"Pareggio tecnico: <b>{name1}</b> e <b>{name2}</b> valgono quasi lo stesso "
            f"({s1:.0f} contro {s2:.0f} punti). La scelta dipende da cosa cerchi: "
            f"investimento, suonabilità o valore assoluto."
        )
    else:
        win, lose = (name1, name2) if s1 > s2 else (name2, name1)
        hi, lo = (s1, s2) if s1 > s2 else (s2, s1)
        intro.append(
            f"<b>{win}</b> vince il confronto con <b>{hi:.0f}</b> punti contro <b>{lo:.0f}</b> "
            f"di {lose}. Il vantaggio nasce dai punteggi qui sotto: non è solo una questione di prezzo."
        )

    # ─── Considerazioni automatiche ───
    for g, p, name, other, po in ((g1, p1, name1, name2, p2), (g2, p2, name2, name1, p1)):
        if p["days"] > 180:
            intro.append(
                f"🛠️ <b>{name}</b> non riceve un setup da {p['days']} giorni (oltre 6 mesi): "
                f"prima di suonarla dal vivo conviene un setup o almeno un cambio corde."
            )
        if p["gain"] > 5 and p["paid"] > 0:
            intro.append(f"📈 <b>{name}</b> sta tenendo il valore: +{p['gain']:.0f}% rispetto a quanto l'hai pagata.")
        elif p["gain"] < -8 and p["paid"] > 0:
            intro.append(f"📉 <b>{name}</b> è sotto il prezzo d'acquisto di {abs(p['gain']):.0f}%: valutala bene se pensi di rivenderla.")
        if p["filled"] <= 2:
            intro.append(f"📋 La scheda di <b>{name}</b> è ancora incompleta ({p['filled']}/{len(SPEC_FIELDS)} specifiche): compilarla rende i confronti futuri più precisi.")

    # ─── Consigli finali ───
    tips = []
    ready1, ready2 = p1["maint"] * 0.6 + p1["cond"] * 0.4, p2["maint"] * 0.6 + p2["cond"] * 0.4
    ready_win = name1 if ready1 >= ready2 else name2
    tips.append(f"🎸 <b>Pronta da suonare subito:</b> {ready_win} (manutenzione + condizione migliori).")

    inv_win = name1 if p1["invest"] >= p2["invest"] else name2
    tips.append(f"💶 <b>Miglior investimento:</b> {inv_win} (resa migliore tra prezzo pagato e valore attuale).")

    val_win = name1 if p1["value"] >= p2["value"] else name2
    tips.append(f"🏆 <b>Valore più alto nel vault:</b> {val_win} ({fmt_currency(max(p1['value'], p2['value']))}).")

    # ─── HTML ───
    def bar(label, icon, a, b, fmt="punteggio"):
        col_a = "#C9A96E" if a >= b else "#8B7355"
        col_b = "#C9A96E" if b >= a else "#8B7355"
        return (
            '<div style="margin-bottom:14px;">'
            '<div style="display:flex; justify-content:space-between; font-family:Inter,sans-serif; font-size:0.72rem; letter-spacing:1.2px; color:#9A9A9A; text-transform:uppercase; margin-bottom:6px;">'
            f'<span>{icon} {label}</span>'
            f'<span style="font-family:JetBrains Mono,monospace; color:#C8C8C8;">{a:.0f} · {b:.0f}</span>'
            '</div>'
            '<div style="display:flex; gap:6px;">'
            f'<div style="flex:1; height:6px; background:#111; border-radius:3px; overflow:hidden;"><div style="width:{a:.0f}%; height:100%; background:{col_a}; border-radius:3px;"></div></div>'
            f'<div style="flex:1; height:6px; background:#111; border-radius:3px; overflow:hidden;"><div style="width:{b:.0f}%; height:100%; background:{col_b}; border-radius:3px;"></div></div>'
            '</div>'
            '</div>'
        )

    score_band = (
        '<div style="display:flex; gap:14px; flex-wrap:wrap; margin:6px 0 22px 0;">'
        f'<div style="flex:1; min-width:180px; background:rgba(201,169,110,0.05); border:1px solid rgba(201,169,110,0.18); border-radius:8px; padding:14px 16px;">'
        f'<div style="font-family:Inter,sans-serif; font-size:0.68rem; letter-spacing:1.6px; color:#8B7355; text-transform:uppercase;">{name1}</div>'
        f'<div style="font-family:Playfair Display,serif; font-size:2rem; color:#C9A96E; line-height:1.2;">{s1:.0f}<span style="font-size:0.9rem; color:#707070;">/100</span></div>'
        f'<div style="font-family:JetBrains Mono,monospace; font-size:0.72rem; color:#707070;">{fmt_currency(p1["value"])} · {p1["days"]} gg dal setup</div>'
        '</div>'
        f'<div style="flex:1; min-width:180px; background:rgba(201,169,110,0.05); border:1px solid rgba(201,169,110,0.18); border-radius:8px; padding:14px 16px;">'
        f'<div style="font-family:Inter,sans-serif; font-size:0.68rem; letter-spacing:1.6px; color:#8B7355; text-transform:uppercase;">{name2}</div>'
        f'<div style="font-family:Playfair Display,serif; font-size:2rem; color:#C9A96E; line-height:1.2;">{s2:.0f}<span style="font-size:0.9rem; color:#707070;">/100</span></div>'
        f'<div style="font-family:JetBrains Mono,monospace; font-size:0.72rem; color:#707070;">{fmt_currency(p2["value"])} · {p2["days"]} gg dal setup</div>'
        '</div>'
        '</div>'
    )

    bars = (
        bar("Valore & investimento", "💶", p1["invest"], p2["invest"])
        + bar("Manutenzione", "🛠️", p1["maint"], p2["maint"])
        + bar("Condizione", "⭐", p1["cond"], p2["cond"])
        + bar("Valore nel vault", "🏆", p1["relative"], p2["relative"])
        + bar("Completezza scheda", "📋", p1["complete"], p2["complete"])
    )

    legend = (
        '<div style="display:flex; justify-content:space-between; font-family:Inter,sans-serif; font-size:0.66rem; color:#505050; letter-spacing:1px; margin-bottom:16px;">'
        f'<span>◀ {name1}</span><span>{name2} ▶</span></div>'
    )

    text_html = "".join(
        f'<p style="font-family:Inter,sans-serif; font-size:0.86rem; color:#C8C8C8; line-height:1.65; margin:0 0 10px 0;">{t}</p>'
        for t in intro
    )
    tips_html = "".join(
        f'<p style="font-family:Inter,sans-serif; font-size:0.84rem; color:#C8C8C8; line-height:1.6; margin:0 0 8px 0;">{t}</p>'
        for t in tips
    )

    return (
        '<div style="background:linear-gradient(160deg, rgba(26,26,26,0.98), rgba(15,15,15,0.98)); border:1px solid rgba(201,169,110,0.22); border-radius:10px; padding:22px 24px; margin-top:18px;">'
        '<div style="display:flex; align-items:center; gap:10px; margin-bottom:4px;">'
        '<span style="font-size:1.4rem;">🤖</span>'
        '<span style="font-family:Playfair Display,serif; font-size:1.05rem; letter-spacing:2px; color:#F5F0E8; text-transform:uppercase;">Analisi IA del confronto</span>'
        '</div>'
        '<div style="font-family:JetBrains Mono,monospace; font-size:0.65rem; letter-spacing:1.5px; color:#505050; text-transform:uppercase; margin-bottom:18px;">Motore locale · nessun dato inviato online</div>'
        + score_band
        + '<div style="margin:0 0 18px 0;">' + text_html + '</div>'
        + '<div style="height:1px; background:linear-gradient(90deg,transparent,rgba(201,169,110,0.25),transparent); margin:4px 0 18px;"></div>'
        + legend + bars
        + '<div style="background:rgba(201,169,110,0.04); border-left:2px solid #C9A96E; border-radius:4px; padding:12px 16px;">'
        + '<div style="font-family:Inter,sans-serif; font-size:0.66rem; letter-spacing:1.6px; color:#C9A96E; text-transform:uppercase; margin-bottom:8px;">Consigli pratici</div>'
        + tips_html + '</div>'
        + '</div>'
    )

# ═══════════════════════════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════════════════════════
with st.sidebar:
    st.header("🎸 Gestione Vault")

    st.markdown("---")
    st.subheader("🖼️ Sfondo")
    bg_upload = st.file_uploader("Carica foto sfondo", type=["jpg", "jpeg", "png"], key="bg_upload")
    if bg_upload is not None:
        bg_path = os.path.join(UPLOAD_DIR, "custom_bg" + os.path.splitext(bg_upload.name)[1])
        with open(bg_path, "wb") as f:
            f.write(bg_upload.read())
        st.success("Sfondo caricato! Ricarica la pagina.")
        st.rerun()
    if st.button("🎨 Tema base (senza foto)", use_container_width=True):
        for ext in [".jpg", ".jpeg", ".png"]:
            p = os.path.join(UPLOAD_DIR, "custom_bg" + ext)
            if os.path.exists(p): os.remove(p)
        st.rerun()

    st.markdown("---")

    guitars = get_guitars()
    total_val = sum(g.get("marketValue", 0) for g in guitars)
    total_paid = sum(g.get("pricePaid", 0) for g in guitars)
    overdue = [g for g in guitars if is_overdue(g.get("lastSetup"))]

    c1, c2 = st.columns(2)
    c1.metric("Chitarre", len(guitars))
    c2.metric("Valore Vault", fmt_currency(total_val), delta=fmt_currency(total_val - total_paid))
    
    urgent_col = st.container()
    with urgent_col:
        if len(overdue) > 0:
            st.markdown(f'<div class="metric-urgent">', unsafe_allow_html=True)
        st.metric("🔴 Setup urgente", len(overdue))
        if len(overdue) > 0:
            st.markdown('</div>', unsafe_allow_html=True)

    # Chart categorie HTML/CSS
    if guitars:
        st.markdown("---")
        st.caption("📊 Distribuzione Categorie")
        cats = {}
        for g in guitars:
            c = g.get("category", "Elettrica")
            cats[c] = cats.get(c, 0) + 1
        total_c = sum(cats.values())
        _parts = ["<div style='margin-bottom:12px;'>"]
        for cat, count in sorted(cats.items(), key=lambda x: -x[1]):
            pct = count / total_c * 100
            col = CATEGORY_COLORS.get(cat, "#808080")
            _parts.append(
                '<div style="margin-bottom:10px;">'
                '<div style="display:flex; justify-content:space-between; font-size:0.7rem; color:#C0C0C0; margin-bottom:4px; font-family:Inter,sans-serif; letter-spacing:1px;">'
                f'<span>{CATEGORY_EMOJI.get(cat, "🎸")} {cat.upper()}</span>'
                f'<span style="font-family:JetBrains Mono,monospace;">{count} ({pct:.0f}%)</span>'
                '</div>'
                '<div style="width:100%; height:4px; background:#0F0F0F; border-radius:2px; overflow:hidden;">'
                f'<div style="width:{pct:.1f}%; height:100%; background:linear-gradient(90deg, {col}60, {col}); border-radius:2px;"></div>'
                '</div>'
                '</div>'
            )
        _parts.append("</div>")
        st.markdown("".join(_parts), unsafe_allow_html=True)

        # Chart valore per marca
        st.caption("📊 Valore per Marca")
        brands = {}
        for g in guitars:
            b = g.get("brand", "Altro")
            brands[b] = brands.get(b, 0) + g.get("marketValue", 0)
        max_val = max(brands.values()) if brands else 1
        _bparts = ["<div style='margin-bottom:12px;'>"]
        for i, (brand, val) in enumerate(sorted(brands.items(), key=lambda x: -x[1])):
            pct = val / max_val * 100
            _bparts.append(
                '<div style="margin-bottom:10px;">'
                '<div style="display:flex; justify-content:space-between; font-size:0.7rem; color:#C0C0C0; margin-bottom:4px; font-family:Inter,sans-serif; letter-spacing:1px;">'
                f'<span>{brand.upper()}</span>'
                f'<span style="font-family:JetBrains Mono,monospace;">{fmt_currency(val)}</span>'
                '</div>'
                '<div style="width:100%; height:4px; background:#0F0F0F; border-radius:2px; overflow:hidden;">'
                f'<div style="width:{pct:.1f}%; height:100%; background:linear-gradient(90deg, #505050, #C9A96E, #E8D5B5); border-radius:2px;"></div>'
                '</div>'
                '</div>'
            )
        _bparts.append("</div>")
        st.markdown("".join(_bparts), unsafe_allow_html=True)

    st.markdown("---")

    # Backup ZIP
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("vault_data.json", json.dumps(st.session_state.db, indent=4, ensure_ascii=False))
        foto_count = 0
        for g in guitars:
            ip = g.get("imagePath", "")
            if ip and os.path.exists(ip):
                zf.write(ip, arcname=os.path.basename(ip))
                foto_count += 1
        for w in get_wishlist():
            ip = w.get("imagePath", "")
            if ip and os.path.exists(ip):
                zf.write(ip, arcname=os.path.basename(ip))
                foto_count += 1
        for a in get_gear():
            ip = a.get("imagePath", "")
            if ip and os.path.exists(ip):
                zf.write(ip, arcname=os.path.basename(ip))
                foto_count += 1
        if os.path.exists(UPLOAD_DIR):
            for fname in os.listdir(UPLOAD_DIR):
                fpath = os.path.join(UPLOAD_DIR, fname)
                if os.path.isfile(fpath) and fname.lower().endswith(('.jpg','.jpeg','.png','.webp')):
                    arc = os.path.basename(fpath)
                    if arc not in [m.filename for m in zf.infolist()]:
                        zf.write(fpath, arcname=arc)
                        foto_count += 1
    buf.seek(0)
    st.download_button("📥 Backup ZIP", data=buf,
                       file_name=f"vault_backup_{datetime.now().strftime('%Y%m%d')}.zip",
                       mime="application/zip", use_container_width=True)
    st.caption(f"💾 {len(guitars)} chitarre + {len(get_gear())} pezzi attrezzatura + foto")

    # Ripristino
    # Messaggio di esito ripristino (sopravvive al rerun)
    _restore_msg = st.session_state.pop("restore_msg", None)
    if _restore_msg:
        (st.success if _restore_msg[0] else st.error)(_restore_msg[1])

    up_bak = st.file_uploader("📤 Ripristina ZIP", type=["zip"], key="restore_zip")
    if up_bak is not None:
        st.caption(f"File pronto: {up_bak.name}")
        if st.button("Sostituisci Database", type="primary", use_container_width=True):
            foto_ripristinate = 0
            try:
                zb = io.BytesIO(up_bak.read())
                with zipfile.ZipFile(zb, 'r') as zf:
                    fl = zf.namelist()
                    jname = next((n for n in fl if os.path.basename(n).lower() == "vault_data.json"), None)
                    if jname is None:
                        jname = next((n for n in fl if n.lower().endswith(".json")), None)
                    if jname is None:
                        raise ValueError("nel file ZIP non c'è nessun file vault_data.json")

                    new_data = json.load(zf.open(jname))
                    if isinstance(new_data, list):
                        new_data = {"guitars": new_data, "wishlist": [], "gear": []}
                    if not isinstance(new_data, dict):
                        raise ValueError("il contenuto del backup non è leggibile")

                    for k in ("guitars", "wishlist", "gear"):
                        if not isinstance(new_data.get(k), list):
                            new_data[k] = []
                    for g in new_data["guitars"]:
                        if not isinstance(g, dict):
                            continue
                        if "category" not in g: g["category"] = "Elettrica"
                        if "maintenanceLog" not in g: g["maintenanceLog"] = []
                    for w in new_data["wishlist"]:
                        if not isinstance(w, dict):
                            continue
                        if "imagePath" not in w: w["imagePath"] = ""
                        if "gearType" not in w: w["gearType"] = "Chitarra"
                    new_data["gear"] = [migrate_gear_item(x) for x in new_data["gear"] if isinstance(x, dict)]

                    # Estrae le foto dallo ZIP nella cartella uploads
                    for name in fl:
                        base_name = os.path.basename(name)
                        if name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and base_name:
                            with open(os.path.join(UPLOAD_DIR, base_name), 'wb') as fo:
                                fo.write(zf.read(name))
                            foto_ripristinate += 1

                # Collegamenti foto: riallinea i percorsi presenti nel backup
                for coll in ("guitars", "wishlist", "gear"):
                    for it in new_data.get(coll, []):
                        rp = resolve_image_path(it.get("imagePath", ""))
                        if rp:
                            it["imagePath"] = rp

                new_data = normalize_ids(new_data)
                st.session_state.db = new_data
                save_data(new_data)
                st.session_state["restore_msg"] = (
                    True,
                    f"✅ Ripristinato: {len(new_data['guitars'])} chitarre · "
                    f"{len(new_data['wishlist'])} wishlist · {len(new_data['gear'])} attrezzature · "
                    f"{foto_ripristinate} foto"
                )
                st.rerun()
            except zipfile.BadZipFile:
                st.error("❌ Il file selezionato non è uno ZIP valido.")
            except Exception as e:
                st.error(f"❌ Ripristino non riuscito: {e}")

    st.markdown("---")
    st.subheader("🤖 Ricerca automatica IA")
    _ai_cfg = load_ai_config()
    if "ai_api_key" not in st.session_state:
        st.session_state["ai_api_key"] = os.environ.get("GEMINI_API_KEY", "") or str(_ai_cfg.get("api_key", "") or "")
    _ai_key_val = st.text_input("Chiave API Google AI Studio", value=st.session_state["ai_api_key"],
                               type="password", key="ai_key_input")
    st.session_state["ai_api_key"] = str(_ai_key_val or "").strip().strip('"').strip("'")
    _ai_saved_model = _ai_cfg.get("model")
    _ai_model_idx = GEMINI_MODELS.index(_ai_saved_model) if _ai_saved_model in GEMINI_MODELS else 0
    _ai_model_val = st.selectbox("Modello", GEMINI_MODELS, index=_ai_model_idx, key="ai_model_sel")
    if st.session_state["ai_api_key"]:
        st.caption(f"✅ Ricerca automatica attiva · modello: {_ai_model_val or GEMINI_MODELS[0]}")
    else:
        st.caption("⚪ Modalità offline: l'app funziona normalmente, senza ricerche automatiche.")
    _ai_remember_val = st.checkbox("Ricorda la chiave su questo computer", value=bool(_ai_cfg.get("api_key")), key="ai_remember")
    if st.button("💾 Salva impostazioni IA", use_container_width=True):
        if _ai_remember_val and st.session_state["ai_api_key"]:
            _ok_save = save_ai_config({"api_key": st.session_state["ai_api_key"], "model": _ai_model_val or GEMINI_MODELS[0]})
            (st.success if _ok_save else st.error)("Impostazioni IA salvate." if _ok_save else "Non riesco a salvare il file ai_config.json.")
        else:
            save_ai_config({})
            st.info("Chiave non salvata: verrà chiesta a ogni avvio.")
    st.caption("La chiave resta solo su questo PC (file ai_config.json) e non viene inclusa nei backup. Alla ricerca vengono inviati solo marca e modello. Senza chiave l'app resta completamente offline.")
    st.markdown("[🔑 Crea la chiave gratuita su Google AI Studio](https://aistudio.google.com/apikey)")
    with st.expander("Come ottengo la chiave?"):
        st.markdown(
            "1. Apri il link qui sopra (Google AI Studio).\n"
            "2. Accedi con il tuo account Google.\n"
            "3. Premi **Create API key** e copiala.\n"
            "4. Incollala nel campo qui sopra e premi **Salva impostazioni IA**."
        )

# ═══════════════════════════════════════════════════════════
#  HEADER
# ═══════════════════════════════════════════════════════════
st.markdown("<h1 style='text-align:center;'>🎸 Guitar Rack & Vault Pro 🎸</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center; color:#707070; font-family:Inter; font-size:0.85rem; letter-spacing:3px; text-transform:uppercase; margin-bottom:2.5rem;'>Collezione · Inventario · Manutenzione · Ricerca Web IA</p>", unsafe_allow_html=True)
st.markdown("<div style='width:60px; height:1px; background:linear-gradient(90deg,transparent,#C9A96E,transparent); margin:0 auto 2.5rem;'></div>", unsafe_allow_html=True)

_wr_global_msg = st.session_state.pop("wr_global_msg", None)
if _wr_global_msg:
    st.success(_wr_global_msg)

# ═══════════════════════════════════════════════════════════
#  TABS PRINCIPALI
# ═══════════════════════════════════════════════════════════
tab_rack, tab_gallery, tab_gear, tab_wishlist, tab_compare = st.tabs([
    "🎸 Rack & Manutenzione", "🖼️ Galleria", "🎚️ Attrezzatura", "💭 Wishlist", "⚖️ Confronto"
])

with tab_rack:
    guitars = get_guitars()

    c1, c2, c3, c4 = st.columns([1.5,2,2,1.5])
    c1.metric("Totale", len(guitars))
    c2.metric("Valore", fmt_currency(sum(g.get("marketValue",0) for g in guitars)), 
              delta=fmt_currency(sum(g.get("marketValue",0) for g in guitars) - sum(g.get("pricePaid",0) for g in guitars)))
    
    with c3:
        urgent_count = len([g for g in guitars if is_overdue(g.get("lastSetup"))])
        if urgent_count > 0:
            st.markdown('<div class="metric-urgent">', unsafe_allow_html=True)
        st.metric("🔴 Urgenti", urgent_count, delta_color="inverse")
        if urgent_count > 0:
            st.markdown('</div>', unsafe_allow_html=True)
            
    with c4:
        st.write("")
        if st.button("➕ Aggiungi Chitarra", use_container_width=True, type="primary"):
            st.session_state.show_form = True
            st.session_state.editing_guitar_id = None
            st.rerun()

    st.divider()

    with st.expander(f"📚 Archivio ricerche IA · {len(RESEARCH_DB)} modelli pronti"):
        st.caption("Apri la scheda di una chitarra e vai nella linguetta **🔎 Web IA** per caricare, modificare o incollare la ricerca. Se aggiungi una chitarra già presente in archivio, la scheda si compila da sola.")
        _brands = {}
        for _entry in RESEARCH_DB:
            _t = _entry["data"]["title"]
            _brands.setdefault(_t.split(" ")[0], []).append(_t)
        _arch_cols = st.columns(2)
        for _i, (_brand, _titles) in enumerate(_brands.items()):
            _arch_cols[_i % 2].markdown(f"**{_brand}**  \n" + "  \n".join(f"· {t}" for t in _titles))

    # FORM CHITARRA
    if st.session_state.show_form:
        sel = None
        idx = None
        if st.session_state.editing_guitar_id:
            for i, g in enumerate(guitars):
                if g["id"] == st.session_state.editing_guitar_id:
                    sel, idx = g, i
                    break
        with st.container(border=True):
            ch, cl = st.columns([4,1])
            ch.subheader("✏️ Modifica" if sel else "➕ Nuova Chitarra")
            if cl.button("❌ Chiudi", use_container_width=True):
                st.session_state.show_form = False
                st.session_state.editing_guitar_id = None
                st.rerun()

            with st.form("guitar_form"):
                uploaded_photo = st.file_uploader("📷 Foto", type=["jpg","jpeg","png","webp"])

                c1, c2, c3 = st.columns(3)
                brand = c1.text_input("Marca *", value=sel["brand"] if sel else "")
                model = c2.text_input("Modello *", value=sel["model"] if sel else "")
                cats = ["Elettrica", "Acustica", "Classica", "Basso", "Altro"]
                cat_idx = cats.index(sel.get("category","Elettrica")) if sel and sel.get("category") in cats else 0
                category = c3.selectbox("Categoria", cats, index=cat_idx)

                c4, c5, c6 = st.columns(3)
                year = c4.number_input("Anno", 1900, 2030, value=int(sel.get("year",2022)) if sel else 2022)
                serial = c5.text_input("Seriale", value=sel.get("serialNumber","") if sel else "")
                factory = c6.text_input("Fabbrica", value=sel.get("factory","") if sel else "")

                c7, c8, c9 = st.columns(3)
                conds = ["Mint", "Ottimo", "Buono", "Relic / Usurato", "Da restaurare"]
                cond_idx = conds.index(sel.get("condition","Ottimo")) if sel and sel.get("condition") in conds else 1
                condition = c7.selectbox("Stato", conds, index=cond_idx)
                price = c8.number_input("Prezzo Pagato €", 0, value=int(sel.get("pricePaid",0)) if sel else 0)
                market_val = c9.number_input("Valore Attuale €", 0, value=int(sel.get("marketValue",0)) if sel else 0)

                st.markdown("#### Specifiche Tecniche")
                s1, s2 = st.columns(2)
                body = s1.text_input("Body", value=sel.get("body","") if sel else "")
                neck = s2.text_input("Manico / Profilo", value=sel.get("neckWood","") if sel else "")
                s3, s4, s5 = st.columns(3)
                fretboard = s3.text_input("Tastiera", value=sel.get("fretboard","") if sel else "")
                pickups = s4.text_input("Pickups", value=sel.get("pickups","") if sel else "")
                hardware = s5.text_input("Hardware / Ponte", value=sel.get("hardware","") if sel else "")

                st.markdown("#### Manutenzione")
                m1, m2, m3 = st.columns(3)
                gauge = m1.text_input("Scalatura Corde", value=sel.get("stringGauge","") if sel else "")
                default_setup = datetime.now().date()
                if sel and sel.get("lastSetup"):
                    try: default_setup = datetime.strptime(sel["lastSetup"], "%Y-%m-%d").date()
                    except: pass
                setup_date = m2.date_input("Data Ultimo Setup", value=default_setup)
                notes = m3.text_input("Note", value=sel.get("notes","") if sel else "")

                submitted = st.form_submit_button("💾 Salva" if sel else "➕ Aggiungi")
                if submitted:
                    if brand and model:
                        gid = sel["id"] if sel else f"g-{int(datetime.now().timestamp())}"
                        img_path = sel.get("imagePath","") if sel else ""
                        if uploaded_photo is not None:
                            img_path = save_image(uploaded_photo, gid, prefix="g_")
                        research_data = normalize_research(sel.get("webResearch")) if sel else find_research(brand, model)
                        new_g = {
                            "id": gid, "brand": brand, "model": model, "category": category,
                            "year": year, "serialNumber": serial, "factory": factory,
                            "condition": condition, "pricePaid": price, "marketValue": market_val,
                            "body": body, "neckWood": neck, "fretboard": fretboard,
                            "pickups": pickups, "hardware": hardware, "stringGauge": gauge,
                            "lastSetup": setup_date.strftime("%Y-%m-%d"), "notes": notes,
                            "imagePath": img_path,
                            "webResearch": research_data,
                            "maintenanceLog": sel.get("maintenanceLog", []) if sel else []
                        }
                        if sel:
                            guitars[idx] = new_g
                            st.success(f"Modifiche a {brand} {model} salvate!")
                        else:
                            guitars.append(new_g)
                            st.success(f"{brand} {model} aggiunta!")
                        set_guitars(guitars)
                        st.session_state.show_form = False
                        st.session_state.editing_guitar_id = None
                        st.rerun()
                    else:
                        st.error("Inserisci almeno Marca e Modello.")
        st.divider()

    # FILTRI
    f1, f2, f3 = st.columns([2,2,2])
    search_q = f1.text_input("🔍 Cerca marca/modello/seriale...", "").lower()
    filter_cat = f2.multiselect("🏷️ Categorie", ["Elettrica","Acustica","Classica","Basso","Altro"], default=[])
    filter_alert = f3.radio("Stato Setup", ["Tutte", "⚠️ Urgenti (>4 mesi)", "✅ In regola"], horizontal=True)

    displayed = guitars[:]
    if search_q:
        displayed = [g for g in displayed if search_q in g.get("brand","").lower() or search_q in g.get("model","").lower() or search_q in g.get("serialNumber","").lower()]
    if filter_cat:
        displayed = [g for g in displayed if g.get("category","Elettrica") in filter_cat]
    if filter_alert == "⚠️ Urgenti (>4 mesi)":
        displayed = [g for g in displayed if is_overdue(g.get("lastSetup"))]
    elif filter_alert == "✅ In regola":
        displayed = [g for g in displayed if not is_overdue(g.get("lastSetup"))]

    if not displayed:
        st.info("Nessuna chitarra trovata.")

    for i, g in enumerate(displayed):
        status, days = maintenance_status(g)
        cat = g.get("category", "Elettrica")
        cat_color = CATEGORY_COLORS.get(cat, "#808080")
        cat_emoji = CATEGORY_EMOJI.get(cat, "🎸")
        stagger_class = f"stagger-{(i % 6) + 1}"

        with st.container(border=True):
            # Aggiungi classe per stagger animation
            st.markdown(f'<div class="{stagger_class}">', unsafe_allow_html=True)
            
            cimg, cinfo = st.columns([1, 3])
            with cimg:
                ip = resolve_image_path(g.get("imagePath"))
                if not (ip and foto_lente(ip, height=205)):
                    st.markdown("""
                    <div style='height:205px; background:linear-gradient(145deg, #141414, #0f0f0f); border-radius:4px; display:flex; align-items:center; justify-content:center; color:#505050; font-size:0.8rem; border:1px dashed rgba(192,192,192,0.1);'>
                        <span style="font-size:2rem; opacity:0.3;">🎸</span>
                    </div>""", unsafe_allow_html=True)

            with cinfo:
                st.markdown(f"""
                <div style="margin-bottom:12px; display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                    <span class="cat-badge" style="background:{cat_color}12; color:{cat_color}; border-color:{cat_color}40;">
                        {cat_emoji} {cat}
                    </span>
                    <span style="font-family:'JetBrains Mono',monospace; font-size:0.75rem; color:#505050; letter-spacing:1px;">{g.get('year','N/D')}</span>
                    {(f'<span class="cat-badge" style="background:rgba(201,169,110,0.07); color:#C9A96E; border-color:rgba(201,169,110,0.35);">🔎 Ricerca IA</span>' if normalize_research(g.get("webResearch")) else '')}
                </div>
                <div style="margin-bottom:14px;">
                    <span style="font-family:'Playfair Display',serif; font-size:1.15rem; color:#F5F0E8; letter-spacing:1px; text-transform:uppercase; font-weight:500;">{g['brand']}</span>
                    <span style="margin:0 8px; color:#C9A96E; font-size:0.9rem;">·</span>
                    <span style="font-family:'Playfair Display',serif; font-size:1.25rem; color:#C9A96E; font-weight:600; letter-spacing:0.5px;">{g['model']}</span>
                </div>
                """, unsafe_allow_html=True)

                progress = min(days / 120.0, 1.0)
                bar_color = "#4CAF50" if status == "ok" else ("#FFC107" if status == "warning" else "#F44336")
                
                st.markdown(f"""
                <div style="margin-bottom:14px; padding:10px 14px; background:rgba(201,169,110,0.03); border-radius:4px; border:1px solid rgba(201,169,110,0.06);">
                    <div style="display:flex; justify-content:space-between; font-size:0.7rem; color:#707070; margin-bottom:6px; font-family:'JetBrains Mono',monospace; letter-spacing:0.5px;">
                        <span>SETUP: {g.get('lastSetup','MAI')}</span>
                        <span style="color:{bar_color}; font-weight:500;">{days} GIORNI FA</span>
                    </div>
                    <div class="setup-bar-container">
                        <div class="setup-bar-fill" style="width:{progress*100}%; background:{bar_color};"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                t1, t2, t3, t4, t5 = st.tabs(["Info & Valore", "Specifiche", "Manutenzione", "🔧 Log", "🔎 Web IA"])
                with t1:
                    c1, c2 = st.columns(2)
                    c1.write(f"**Seriale:** `{g.get('serialNumber','N/D')}`")
                    c1.write(f"**Origine:** {g.get('factory','N/D')}")
                    c2.write(f"**Stato:** {g.get('condition')}")
                    c2.write(f"**Prezzo:** {fmt_currency(g.get('pricePaid',0))} → **Valore:** {fmt_currency(g.get('marketValue',0))}")
                with t2:
                    st.write(f"**Body:** {g.get('body','N/D')} | **Manico:** {g.get('neckWood','N/D')} | **Tastiera:** {g.get('fretboard','N/D')}")
                    st.write(f"**Pickups:** {g.get('pickups','N/D')} | **Hardware:** {g.get('hardware','N/D')}")
                with t3:
                    st.write(f"**Corde:** `{g.get('stringGauge','N/D')}`")
                    st.write(f"**Note:** {g.get('notes','Nessuna')}")
                with t4:
                    log = g.get("maintenanceLog", [])
                    if log:
                        for entry in sorted(log, key=lambda x: x.get("date",""), reverse=True):
                            st.markdown(f"""
                            <div style="border-left:2px solid rgba(201,169,110,0.25); padding-left:12px; margin-bottom:10px; animation: slideIn 0.4s ease-out;">
                                <span style="color:#F5F0E8; font-family:'Playfair Display',serif; font-size:0.8rem; letter-spacing:1px;"><b>{entry.get('date')}</b> — {entry.get('type','Intervento').upper()}</span><br/>
                                <span style="color:#707070; font-size:0.78rem; font-family:'Inter',sans-serif;">{entry.get('notes','')}</span>
                                {f'<br/><span style="color:#C9A96E; font-family:JetBrains Mono,monospace; font-size:0.75rem;">€ {entry.get("cost",0)}</span>' if entry.get('cost') else ''}
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.caption("Nessun intervento registrato.")

                    with st.expander("➕ Aggiungi intervento"):
                        with st.form(key=f"log_form_{g['id']}"):
                            l1, l2, l3 = st.columns(3)
                            log_date = l1.date_input("Data", value=datetime.now().date(), key=f"ld_{g['id']}")
                            log_type = l2.text_input("Tipo (es. Setup, Cambio corde)", value="Setup", key=f"lt_{g['id']}")
                            log_cost = l3.number_input("Costo €", 0, value=0, key=f"lc_{g['id']}")
                            log_notes = st.text_area("Note dettagliate", key=f"ln_{g['id']}")
                            if st.form_submit_button("Aggiungi al log"):
                                new_entry = {
                                    "date": log_date.strftime("%Y-%m-%d"),
                                    "type": log_type,
                                    "cost": log_cost,
                                    "notes": log_notes
                                }
                                g["maintenanceLog"].append(new_entry)
                                if "setup" in log_type.lower() or "corde" in log_type.lower():
                                    g["lastSetup"] = log_date.strftime("%Y-%m-%d")
                                set_guitars(guitars)
                                st.success("Intervento aggiunto!")
                                st.rerun()

                with t5:
                    _flash = st.session_state.pop(f"wr_flash_{g['id']}", None)
                    if _flash:
                        (st.success if _flash[0] == "ok" else st.error)(_flash[1])

                    _wr = normalize_research(g.get("webResearch"))
                    _archive = find_research(g.get("brand", ""), g.get("model", ""))
                    _wv = int(st.session_state.get(f"wr_ver_{g['id']}", 0))

                    if _wr:
                        st.markdown(research_html(_wr, g.get("brand", ""), g.get("model", "")),
                                    unsafe_allow_html=True)
                    else:
                        st.markdown(
                            "<div class='wr-empty'>🕵️ <b>Nessuna ricerca salvata.</b><br/>"
                            "Qui tieni la scheda completa del modello: storia, specifiche ufficiali, "
                            "prezzi di mercato, pro e contro, chitarristi celebri e curiosità. "
                            "I dati restano nel tuo file locale, l'app non si collega a internet.</div>",
                            unsafe_allow_html=True,
                        )
                        if _archive:
                            st.caption(f"✅ Nell'archivio IA c'è già una scheda pronta per **{_archive.get('title')}**.")

                    st.markdown(
                        '<div class="wr-links">' + "".join(
                            f'<a class="wr-btn" href="{html_escape(u, quote=True)}" target="_blank" rel="noopener">{l}</a>'
                            for l, u in research_links(g.get("brand", ""), g.get("model", ""))
                        ) + "</div>",
                        unsafe_allow_html=True,
                    )

                    if _archive and not _wr:
                        if st.button("📥 Carica dall'archivio IA", key=f"wr_load_{g['id']}", use_container_width=True):
                            _payload = normalize_research(dict(_archive, updated=datetime.now().strftime("%Y-%m-%d")))
                            update_guitar_research(g["id"], _payload)
                            _research_flash(g["id"], "Scheda di ricerca caricata dall'archivio IA.")
                            st.rerun()

                    _edit_open = st.session_state.get(f"wr_edit_{g['id']}", False)
                    if st.button(("✏️ Chiudi editor ricerca" if _edit_open else "✏️ Modifica / incolla ricerca"),
                                 key=f"wr_edit_btn_{g['id']}", use_container_width=True):
                        st.session_state[f"wr_edit_{g['id']}"] = not _edit_open
                        st.rerun()

                    if _edit_open:
                        with st.form(key=f"wr_form_{g['id']}"):
                            st.markdown("###### 📚 Compila dall'archivio IA")
                            _opts = ["— scegli dall'archivio —"] + [e["data"]["title"] for e in RESEARCH_DB]
                            ac1, ac2 = st.columns([3, 2])
                            _arch_sel = ac1.selectbox("Archivio IA", _opts, key=f"wr_arch_sel_{g['id']}")
                            _overwrite = ac2.checkbox("Sovrascrivi la ricerca attuale", value=False, key=f"wr_ow_{g['id']}")

                            st.markdown("###### ✍️ Campi della scheda")
                            _title = st.text_input("Titolo scheda",
                                                   value=_wr.get("title") or f"{g.get('brand', '')} {g.get('model', '')}",
                                                   key=f"wr_t_{g['id']}_{_wv}")
                            _summary = st.text_area("Panoramica", value=_wr.get("summary", ""), height=90, key=f"wr_sum_{g['id']}_{_wv}")
                            fc1, fc2 = st.columns(2)
                            _history = fc1.text_area("Storia & produzione", value=_wr.get("history", ""), height=120, key=f"wr_h_{g['id']}_{_wv}")
                            _specs = fc2.text_area("Specifiche ufficiali", value=_wr.get("specs", ""), height=120, key=f"wr_sp_{g['id']}_{_wv}")
                            fc3, fc4 = st.columns(2)
                            _market = fc3.text_area("Mercato & prezzo", value=_wr.get("market", ""), height=110, key=f"wr_mk_{g['id']}_{_wv}")
                            _pros = fc4.text_area("Punti di forza", value=_wr.get("pros", ""), height=110, key=f"wr_pr_{g['id']}_{_wv}")
                            fc5, fc6 = st.columns(2)
                            _cons = fc5.text_area("Da valutare / contro", value=_wr.get("cons", ""), height=110, key=f"wr_cn_{g['id']}_{_wv}")
                            _artists = fc6.text_area("Chitarristi & contesto", value=_wr.get("artists", ""), height=110, key=f"wr_ar_{g['id']}_{_wv}")
                            _curiosity = st.text_area("Lo sapevi? (curiosità)", value=_wr.get("curiosity", ""), height=80, key=f"wr_cu_{g['id']}_{_wv}")
                            _src_txt = st.text_area(
                                "Fonti — una per riga nel formato  Titolo | https://link",
                                value="\n".join(f"{s.get('label') or s.get('url')} | {s.get('url')}" for s in _wr.get("sources", [])),
                                height=90,
                                key=f"wr_src_{g['id']}_{_wv}",
                            )
                            bc1, bc2 = st.columns(2)
                            _apply_clicked = bc1.form_submit_button("📥 Applica dall'archivio")
                            _save_clicked = bc2.form_submit_button("💾 Salva ricerca", type="primary")

                            if _apply_clicked:
                                _entry = next((e["data"] for e in RESEARCH_DB if e["data"]["title"] == _arch_sel), None)
                                if _entry is None:
                                    st.warning("Scegli un modello dall'archivio.")
                                elif _wr and not _overwrite:
                                    st.warning("Spunta 'Sovrascrivi la ricerca attuale' per sostituirla.")
                                else:
                                    _payload = normalize_research(dict(_entry, updated=datetime.now().strftime("%Y-%m-%d")))
                                    update_guitar_research(g["id"], _payload)
                                    _research_flash(g["id"], "Scheda di ricerca applicata dall'archivio IA.")
                                    st.rerun()

                            if _save_clicked:
                                _sources = []
                                for _line in _src_txt.splitlines():
                                    _line = _line.strip()
                                    if not _line:
                                        continue
                                    if "|" in _line:
                                        _lab, _url = _line.split("|", 1)
                                    else:
                                        _lab, _url = _line, _line
                                    _url = _safe_url(_url)
                                    if _url:
                                        _sources.append({"label": _lab.strip() or _url, "url": _url})
                                _payload = normalize_research({
                                    "title": _title, "summary": _summary, "history": _history,
                                    "specs": _specs, "market": _market, "pros": _pros,
                                    "cons": _cons, "artists": _artists, "curiosity": _curiosity,
                                    "sources": _sources, "updated": datetime.now().strftime("%Y-%m-%d"),
                                })
                                if not _payload:
                                    st.error("Scrivi almeno un campo della ricerca prima di salvare.")
                                else:
                                    update_guitar_research(g["id"], _payload)
                                    _research_flash(g["id"], "Ricerca salvata nella scheda.")
                                    st.rerun()

                    if _wr:
                        if st.session_state.get(f"wr_del_confirm_{g['id']}"):
                            st.warning("Vuoi davvero cancellare la ricerca salvata per questa chitarra?")
                            dc1, dc2 = st.columns(2)
                            if dc1.button("✅ Sì, cancella", key=f"wr_del_yes_{g['id']}", type="primary", use_container_width=True):
                                update_guitar_research(g["id"], {})
                                st.session_state.pop(f"wr_del_confirm_{g['id']}", None)
                                _research_flash(g["id"], "Ricerca eliminata dalla scheda.")
                                st.rerun()
                            if dc2.button("↩️ No, mantieni", key=f"wr_del_no_{g['id']}", use_container_width=True):
                                st.session_state.pop(f"wr_del_confirm_{g['id']}", None)
                                st.rerun()
                        else:
                            if st.button("🗑️ Cancella ricerca", key=f"wr_del_{g['id']}"):
                                st.session_state[f"wr_del_confirm_{g['id']}"] = True
                                st.rerun()

                    st.markdown("---")
                    if st.session_state.get("ai_api_key"):
                        _ai_over = st.checkbox("Sovrascrivi la ricerca attuale", value=not bool(_wr), key=f"ai_over_{g['id']}")
                        if st.button("🌐 Cerca ora sul web con l'IA", key=f"ai_run_{g['id']}", type="primary", use_container_width=True):
                            if _wr and not _ai_over:
                                st.warning("Spunta 'Sovrascrivi la ricerca attuale' per sostituirla.")
                            else:
                                with st.spinner("L'IA sta cercando sul web: può richiedere 20-40 secondi..."):
                                    _res, _err = gemini_research(
                                        st.session_state.get("ai_api_key", ""),
                                        (st.session_state.get("ai_model_sel") or GEMINI_MODELS[0]),
                                        g.get("brand", ""), g.get("model", ""), str(g.get("year", "") or ""),
                                    )
                                if _err:
                                    st.error(_err)
                                else:
                                    update_guitar_research(g["id"], _res)
                                    _research_flash(g["id"], "Ricerca web completata: scheda aggiornata.")
                                    st.rerun()
                    else:
                        st.caption("⚡ Ricerca automatica: inserisci la chiave gratuita nella barra laterale → 🤖 Ricerca automatica IA.")

                a1, a2, a3, a4 = st.columns(4)
                if a1.button("✏️ Modifica", key=f"edit_{g['id']}"):
                    st.session_state.show_form = True
                    st.session_state.editing_guitar_id = g["id"]
                    st.rerun()
                if a2.button("🔄 Setup Oggi", key=f"setup_{g['id']}"):
                    g["lastSetup"] = datetime.now().strftime("%Y-%m-%d")
                    g["maintenanceLog"].append({
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "type": "Setup rapido",
                        "cost": 0,
                        "notes": "Segnato come fatto oggi"
                    })
                    set_guitars(guitars)
                    st.success("Setup aggiornato!")
                    st.rerun()
                if a3.button("📄 Scheda", key=f"card_{g['id']}"):
                    st.download_button("Scarica JSON", data=json.dumps(g, indent=2, ensure_ascii=False),
                                       file_name=f"{g['brand']}_{g['model']}.json", mime="application/json",
                                       key=f"dl_{g['id']}")
                if a4.button("🗑️ Elimina", key=f"del_{g['id']}", type="primary"):
                    if g.get("imagePath") and os.path.exists(g["imagePath"]):
                        try: os.remove(g["imagePath"])
                        except: pass
                    set_guitars([x for x in guitars if x["id"] != g["id"]])
                    st.rerun()
            
            st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  TAB 2: GALLERIA
# ═══════════════════════════════════════════════════════════
with tab_gallery:
    guitars = get_guitars()
    st.subheader("🖼️ Galleria Collezione")
    st.caption("🔍 Lente dinamica: muovi il mouse sulla foto e il dettaglio al 100% ti segue punto per punto.")
    if not guitars:
        st.info("Nessuna chitarra da mostrare.")
    else:
        gcat = st.multiselect("Filtra categoria", ["Elettrica","Acustica","Classica","Basso","Altro"], default=[], key="gal_cat")
        gal_items = guitars
        if gcat:
            gal_items = [g for g in gal_items if g.get("category","Elettrica") in gcat]

        cols_per_row = 4
        rows = [gal_items[i:i+cols_per_row] for i in range(0, len(gal_items), cols_per_row)]
        for row_idx, row in enumerate(rows):
            cols = st.columns(cols_per_row)
            for col_idx, (col, g) in enumerate(zip(cols, row)):
                with col:
                    ip = resolve_image_path(g.get("imagePath"))
                    has_img = bool(ip)
                    
                    # Effetto polaroid
                    st.markdown(f'<div class="polaroid stagger-{(col_idx % 6) + 1}">', unsafe_allow_html=True)
                    
                    if has_img and not foto_lente(ip, height=175):
                        has_img = False

                    if not has_img:
                        st.markdown("""
                        <div style='height:175px; background:linear-gradient(145deg, #1a1a1a, #141414); display:flex; align-items:center; justify-content:center; color:#505050; font-size:0.8rem;'>
                            <span style="font-size:2.5rem; opacity:0.2;">🎸</span>
                        </div>""", unsafe_allow_html=True)
                    
                    st.markdown(f"""
                    <center style="margin-top:10px;">
                        <b style='color:#F5F0E8; font-family:"Playfair Display",serif; font-size:0.8rem; letter-spacing:1px; text-transform:uppercase; font-weight:500;'>{g['brand']}</b><br/>
                        <span style='color:#707070; font-size:0.75rem; font-family:Inter;'>{g['model']}</span><br/>
                        <span class="cat-badge" style="background:{CATEGORY_COLORS.get(g.get('category','Elettrica'), '#808080')}10; color:{CATEGORY_COLORS.get(g.get('category','Elettrica'), '#808080')}; border-color:{CATEGORY_COLORS.get(g.get('category','Elettrica'), '#808080')}35; margin-top:6px; display:inline-block;">
                            {CATEGORY_EMOJI.get(g.get('category','Elettrica'), '🎸')} {g.get('category','Elettrica')}
                        </span>
                    </center>
                    """, unsafe_allow_html=True)
                    
                    st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  TAB 3: WISHLIST (con foto)
# ═══════════════════════════════════════════════════════════
with tab_wishlist:
    wishlist = get_wishlist()
    st.subheader("💭 Gear Wanted")

    c1, c2 = st.columns([3,1])
    c1.markdown("Traccia gli strumenti che vorresti acquistare.")
    with c2:
        if st.button("➕ Aggiungi Desiderio", use_container_width=True):
            st.session_state.show_wishlist_form = True
            st.session_state.editing_wish_id = None
            st.rerun()

    if st.session_state.show_wishlist_form:
        wsel = None
        widx = None
        if st.session_state.editing_wish_id:
            for i, w in enumerate(wishlist):
                if w["id"] == st.session_state.editing_wish_id:
                    wsel, widx = w, i
                    break
        with st.container(border=True):
            ch, cl = st.columns([4,1])
            ch.subheader("✏️ Modifica Desiderio" if wsel else "➕ Nuovo Desiderio")
            if cl.button("❌ Chiudi", key="close_wish"):
                st.session_state.show_wishlist_form = False
                st.session_state.editing_wish_id = None
                st.rerun()

            with st.form("wish_form"):
                w_upload = st.file_uploader("📷 Foto dello strumento desiderato", type=["jpg","jpeg","png","webp"])

                w1, w2, w3 = st.columns(3)
                w_brand = w1.text_input("Marca *", value=wsel["brand"] if wsel else "")
                w_model = w2.text_input("Modello *", value=wsel["model"] if wsel else "")
                wish_cat_opts = ["Elettrica", "Acustica", "Classica", "Basso", "Altro"] + GEAR_TYPES
                w_cur_cat = (wsel.get("category", "Elettrica") if wsel else "Elettrica")
                w_cat = w3.selectbox("Categoria / Tipo gear", wish_cat_opts,
                                     index=wish_cat_opts.index(w_cur_cat) if w_cur_cat in wish_cat_opts else 0,
                                     key="wish_cat_sel")
                w4, w5, w6 = st.columns(3)
                w_budget = w4.number_input("Budget €", 0, value=int(wsel.get("budget",0)) if wsel else 0)
                w_priority = w5.selectbox("Priorità", ["Alta","Media","Bassa"],
                                          index=["Alta","Media","Bassa"].index(wsel.get("priority","Media")) if wsel else 1)
                w_year = w6.number_input("Anno", 1900, 2030, value=int(wsel.get("year","")) if wsel and wsel.get("year") else 2024)
                w_notes = st.text_area("Note / Link", value=wsel.get("notes","") if wsel else "")

                if st.form_submit_button("💾 Salva"):
                    if w_brand and w_model:
                        wid = wsel["id"] if wsel else f"w-{int(datetime.now().timestamp())}"
                        w_img = wsel.get("imagePath","") if wsel else ""
                        if w_upload is not None:
                            w_img = save_image(w_upload, wid, prefix="w_")
                        new_w = {
                            "id": wid, "brand": w_brand, "model": w_model, "category": w_cat,
                            "gearType": w_cat if w_cat in GEAR_TYPES else "Chitarra",
                            "budget": w_budget, "priority": w_priority, "year": w_year,
                            "notes": w_notes, "imagePath": w_img
                        }
                        if wsel:
                            wishlist[widx] = new_w
                        else:
                            wishlist.append(new_w)
                        set_wishlist(wishlist)
                        st.session_state.show_wishlist_form = False
                        st.session_state.editing_wish_id = None
                        st.rerun()
                    else:
                        st.error("Inserisci Marca e Modello.")
        st.divider()

    if not wishlist:
        st.info("La wishlist è vuota.")
    else:
        prio_order = {"Alta":0, "Media":1, "Bassa":2}
        wishlist.sort(key=lambda x: prio_order.get(x.get("priority","Media"), 1))

        for i, w in enumerate(wishlist):
            pcol = {"Alta":"#F44336", "Media":"#FFC107", "Bassa":"#4CAF50"}.get(w.get("priority","Media"), "#707070")
            prio_class = {"Alta":"priority-high", "Media":"priority-medium", "Bassa":"priority-low"}.get(w.get("priority","Media"), "")
            
            with st.container(border=True):
                st.markdown(f'<div class="{prio_class} stagger-{(i % 6) + 1}" style="padding: 4px; border-radius: 4px;">', unsafe_allow_html=True)
                
                cimg, cinfo = st.columns([1, 3])
                with cimg:
                    _wip = resolve_image_path(w.get("imagePath"))
                    if not (_wip and foto_lente(_wip, height=190)):
                        st.markdown("""
                        <div style='height:190px; background:linear-gradient(145deg, #141414, #0f0f0f); border-radius:4px; display:flex; align-items:center; justify-content:center; color:#505050; font-size:0.75rem; border:1px dashed rgba(192,192,192,0.1);'>
                            <span style="font-size:2rem; opacity:0.3;">💭</span>
                        </div>""", unsafe_allow_html=True)

                with cinfo:
                    st.markdown(f"""
                    <b style="color:#F5F0E8; font-family:'Playfair Display',serif; font-size:1.05rem; letter-spacing:1.5px; text-transform:uppercase; font-weight:500;">{w['brand']} {w['model']}</b>
                    <span class="cat-badge" style="background:{pcol}18; color:{pcol}; border-color:{pcol}50; margin-left:8px;">
                        {w.get('priority','MEDIA')}
                    </span>
                    <br/><span style="color:#707070; font-size:0.78rem; font-family:Inter; letter-spacing:0.3px;">{w.get('category','Elettrica')} · Budget {fmt_currency(w.get('budget',0))} · Anno {w.get('year','N/D')}</span>
                    """, unsafe_allow_html=True)
                    if w.get("notes"):
                        st.caption(w["notes"])

                    a1, a2, a3 = st.columns([1,1,1])
                    if a1.button("✏️ Modifica", key=f"wedit_{w['id']}"):
                        st.session_state.show_wishlist_form = True
                        st.session_state.editing_wish_id = w["id"]
                        st.rerun()
                    if a2.button("🗑️ Elimina", key=f"wdel_{w['id']}", type="primary"):
                        if w.get("imagePath") and os.path.exists(w["imagePath"]):
                            try: os.remove(w["imagePath"])
                            except: pass
                        set_wishlist([x for x in wishlist if x["id"] != w["id"]])
                        st.rerun()
                    # Pulsante "Acquistato" per spostare in collezione
                    if a3.button("🛒 Acquistato!", key=f"wbuy_{w['id']}"):
                        cat = w.get("category", "Elettrica")
                        is_gear = cat in GEAR_TYPES
                        new_id = (f"a-{int(datetime.now().timestamp())}" if is_gear else f"g-{int(datetime.now().timestamp())}")
                        if is_gear:
                            new_a = {
                                "id": new_id, "type": cat,
                                "brand": w["brand"], "model": w["model"],
                                "year": str(w.get("year", "")), "serialNumber": "",
                                "condition": "Ottimo",
                                "purchaseDate": datetime.now().strftime("%Y-%m-%d"),
                                "pricePaid": w.get("budget", 0), "marketValue": w.get("budget", 0),
                                "technology": "", "wattage": "", "effectType": "",
                                "trueBypass": "", "location": "",
                                "notes": f"Acquistato dalla wishlist. {w.get('notes','')}",
                                "imagePath": w.get("imagePath", ""),
                                "maintenanceLog": []
                            }
                            gl = get_gear(); gl.append(new_a); set_gear(gl)
                        else:
                            new_g = {
                                "id": new_id,
                                "brand": w["brand"],
                                "model": w["model"],
                                "category": cat,
                                "year": w.get("year", 2024),
                                "serialNumber": "",
                                "factory": "",
                                "condition": "Ottimo",
                                "pricePaid": w.get("budget", 0),
                                "marketValue": w.get("budget", 0),
                                "body": "", "neckWood": "", "fretboard": "",
                                "pickups": "", "hardware": "",
                                "stringGauge": "",
                                "lastSetup": datetime.now().strftime("%Y-%m-%d"),
                                "notes": f"Acquistato dalla wishlist. {w.get('notes','')}",
                                "imagePath": w.get("imagePath", ""),
                                "webResearch": find_research(w["brand"], w["model"]),
                                "maintenanceLog": []
                            }
                            guitars = get_guitars()
                            guitars.append(new_g)
                            set_guitars(guitars)
                        set_wishlist([x for x in wishlist if x["id"] != w["id"]])
                        st.success(f"✅ {w['brand']} {w['model']} aggiunto a " + ("Attrezzatura!" if is_gear else "collezione!"))
                        st.rerun()
                
                st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  TAB 4: CONFRONTO
# ═══════════════════════════════════════════════════════════
with tab_compare:
    st.subheader("⚖️ Confronta due strumenti")
    st.caption("🔍 Lente dinamica: muovi il mouse sulle foto per vedere il dettaglio al 100%.")
    guitars = get_guitars()
    if len(guitars) < 2:
        st.info("Aggiungi almeno 2 chitarre per usare il confronto.")
    else:
        opts = {f"{g['brand']} {g['model']} ({g.get('year','')})": g for g in guitars}
        c1, c2 = st.columns(2)
        sel1 = c1.selectbox("Strumento 1", list(opts.keys()), index=0)
        sel2 = c2.selectbox("Strumento 2", list(opts.keys()), index=min(1, len(opts)-1))

        if sel1 and sel2 and sel1 != sel2:
            g1, g2 = opts[sel1], opts[sel2]

            f1, f2 = st.columns(2)
            for col, g in zip([f1, f2], [g1, g2]):
                with col:
                    ip = resolve_image_path(g.get("imagePath"))
                    if ip:
                        st.markdown('<div style="border-radius:4px; overflow:hidden; box-shadow: 0 8px 24px rgba(0,0,0,0.5);">', unsafe_allow_html=True)
                        foto_lente(ip, height=300)
                        st.markdown('</div>', unsafe_allow_html=True)
                    else:
                        st.markdown("""
                        <div style='height:300px; background:linear-gradient(145deg, #141414, #0f0f0f); border-radius:4px; display:flex; align-items:center; justify-content:center; color:#505050; font-size:0.9rem; border:1px dashed rgba(192,192,192,0.1);'>
                            <span style="font-size:3rem; opacity:0.2;"></span>
                        </div>""", unsafe_allow_html=True)

            fields = [
                ("Categoria", "category"), ("Anno", "year"), ("Seriale", "serialNumber"),
                ("Fabbrica", "factory"), ("Stato", "condition"), ("Prezzo Pagato", "pricePaid"),
                ("Valore Attuale", "marketValue"), ("Body", "body"), ("Manico", "neckWood"),
                ("Tastiera", "fretboard"), ("Pickups", "pickups"), ("Hardware", "hardware"),
                ("Corde", "stringGauge"), ("Ultimo Setup", "lastSetup"), ("Note", "notes")
            ]

            st.markdown("<br/>", unsafe_allow_html=True)
            for label, key in fields:
                v1 = g1.get(key, "N/D")
                v2 = g2.get(key, "N/D")
                if key in ["pricePaid", "marketValue"]:
                    v1 = fmt_currency(v1) if v1 else "N/D"
                    v2 = fmt_currency(v2) if v2 else "N/D"
                col_l, col_v1, col_v2 = st.columns([1,2,2])
                col_l.markdown(f"<span style='color:#707070; font-size:0.8rem; font-family:Playfair Display,serif; letter-spacing:1.5px; text-transform:uppercase;'>{label}</span>", unsafe_allow_html=True)
                col_v1.markdown(f"<span style='color:#F5F0E8; font-size:0.88rem; font-family:Inter,sans-serif;'>{v1}</span>", unsafe_allow_html=True)
                col_v2.markdown(f"<span style='color:#F5F0E8; font-size:0.88rem; font-family:Inter,sans-serif;'>{v2}</span>", unsafe_allow_html=True)
                st.markdown("<hr style='margin:4px 0; border:none; height:1px; background:linear-gradient(90deg,transparent,rgba(192,192,192,0.1),transparent);'>", unsafe_allow_html=True)

            st.markdown("<br/>", unsafe_allow_html=True)
            st.caption("🤖 Vuoi un parere in più? L'analisi IA confronta valore, manutenzione, condizione e completezza della scheda. Gira in locale: nessun dato esce dal computer.")
            if st.button("🤖 Compara con la IA", type="primary", use_container_width=True,
                         key=f"ai_cmp_{g1['id']}_{g2['id']}"):
                st.session_state["ai_cmp_pair"] = [g1["id"], g2["id"]]

            if st.session_state.get("ai_cmp_pair") == [g1["id"], g2["id"]]:
                st.markdown(ai_compare(g1, g2), unsafe_allow_html=True)
        else:
            st.warning("Seleziona due strumenti diversi.")


# ═══════════════════════════════════════════════════════════
#  TAB 3.5: ATTREZZATURA (Amplificatori · Modeler · Pedali)
# ═══════════════════════════════════════════════════════════
with tab_gear:
    st.subheader("🎚️ Attrezzatura — Amplificatori · Modeler · Pedali")
    st.caption("Resoconto dettagliato di ampli, modeler e pedali: foto, valore, stato e storico interventi.")

    gear = get_gear()

    # Selettore tipo con tasti rapidi
    st.markdown("**Filtra per tipo:**")
    gsel_cols = st.columns(3)
    for i, t in enumerate(GEAR_TYPES):
        n_t = len([a for a in gear if a.get("type") == t])
        with gsel_cols[i]:
            active = st.session_state.gear_sel_type == t
            label = f"{GEAR_TYPE_EMOJI[t]} {t} ({n_t})"
            if st.button(label, use_container_width=True,
                         type="primary" if active else "secondary",
                         key=f"gearsel_{t}"):
                st.session_state.gear_sel_type = t
                st.rerun()

    sel_type = st.session_state.gear_sel_type

    # Metriche rapide sul tipo selezionato
    gear_of_type = [a for a in gear if a.get("type") == sel_type]
    plural_map = {"Amplificatore": "Amplificatori", "Modeler": "Modeler", "Pedale": "Pedali"}
    m1, m2, m3, m4 = st.columns([1.4, 1.8, 1.8, 1.4])
    m1.metric(plural_map.get(sel_type, sel_type), len(gear_of_type))
    m2.metric("Valore tot.", fmt_currency(sum(a.get("marketValue", 0) for a in gear_of_type)))
    spent = sum(a.get("pricePaid", 0) for a in gear_of_type)
    tot_val = sum(a.get("marketValue", 0) for a in gear_of_type)
    m3.metric("Valore", fmt_currency(tot_val), delta=fmt_currency(tot_val - spent))
    with m4:
        st.write("")
        if st.button("➕ Aggiungi", use_container_width=True, type="primary", key="gear_add_btn"):
            st.session_state.show_gear_form = True
            st.session_state.editing_gear_id = None
            st.rerun()

    st.divider()

    # ─── FORM ATTREZZATURA ───
    if st.session_state.show_gear_form:
        asel = None
        aidx = None
        if st.session_state.editing_gear_id:
            for i, a in enumerate(gear):
                if a["id"] == st.session_state.editing_gear_id:
                    asel, aidx = a, i
                    break
        with st.container(border=True):
            ch, cl = st.columns([4, 1])
            ch.subheader("✏️ Modifica pezzo" if asel else "➕ Nuovo pezzo di attrezzatura")
            if cl.button("❌ Chiudi", use_container_width=True, key="gear_close"):
                st.session_state.show_gear_form = False
                st.session_state.editing_gear_id = None
                st.rerun()

            with st.form("gear_form"):
                a_photo = st.file_uploader("📷 Foto", type=["jpg", "jpeg", "png", "webp"], key="gear_photo")

                g1, g2, g3 = st.columns(3)
                atype_idx = GEAR_TYPES.index(asel.get("type")) if asel and asel.get("type") in GEAR_TYPES else GEAR_TYPES.index(sel_type)
                a_type = g1.selectbox("Tipo *", GEAR_TYPES, index=atype_idx, key="gear_type_sel")
                a_brand = g2.text_input("Marca *", value=asel["brand"] if asel else "", key="gear_brand")
                a_model = g3.text_input("Modello *", value=asel["model"] if asel else "", key="gear_model")

                g4, g5, g6 = st.columns(3)
                a_year = g4.text_input("Anno", value=str(asel.get("year", "")) if asel else "", key="gear_year")
                a_serial = g5.text_input("Seriale", value=asel.get("serialNumber", "") if asel else "", key="gear_serial")
                cond_idx = GEAR_CONDITIONS.index(asel.get("condition")) if asel and asel.get("condition") in GEAR_CONDITIONS else 1
                a_cond = g6.selectbox("Stato", GEAR_CONDITIONS, index=cond_idx, key="gear_cond")

                g7, g8, g9 = st.columns(3)
                default_pd = datetime.now().date()
                if asel and asel.get("purchaseDate"):
                    try: default_pd = datetime.strptime(asel["purchaseDate"], "%Y-%m-%d").date()
                    except: pass
                a_pdate = g7.date_input("Data acquisto", value=default_pd, key="gear_pdate")
                a_price = g8.number_input("Prezzo pagato €", 0, value=int(asel.get("pricePaid", 0)) if asel else 0, key="gear_price")
                a_value = g9.number_input("Valore attuale €", 0, value=int(asel.get("marketValue", 0)) if asel else 0, key="gear_value")

                st.markdown("#### Specifiche")
                tech_opts = [""] + GEAR_TECH.get(a_type, [])
                tech_idx = tech_opts.index(asel.get("technology")) if asel and asel.get("technology") in tech_opts else 0
                s1, s2, s3 = st.columns(3)
                a_tech = s1.selectbox("Tipologia / Effetto", tech_opts, index=tech_idx, key=f"gear_tech_{a_type}")
                a_watt = s2.text_input("Potenza (W) / Dettagli", value=asel.get("wattage", "") if asel else "", key="gear_watt")
                bypass_idx = ["", "Sì", "No"].index(asel.get("trueBypass")) if asel and asel.get("trueBypass") in ["", "Sì", "No"] else 0
                a_bypass = s3.selectbox("True Bypass", ["", "Sì", "No"], index=bypass_idx, key="gear_bypass")

                s4, s5 = st.columns(2)
                a_loc = s4.text_input("Posizione / Collocazione", value=asel.get("location", "") if asel else "", key="gear_loc")
                a_notes = s5.text_input("Note", value=asel.get("notes", "") if asel else "", key="gear_notes")

                if st.form_submit_button("💾 Salva" if asel else "➕ Aggiungi"):
                    if a_brand and a_model:
                        aid = asel["id"] if asel else f"a-{int(datetime.now().timestamp())}"
                        a_img = asel.get("imagePath", "") if asel else ""
                        if a_photo is not None:
                            a_img = save_image(a_photo, aid, prefix="a_")
                        new_a = {
                            "id": aid, "type": a_type, "brand": a_brand, "model": a_model,
                            "year": a_year, "serialNumber": a_serial, "condition": a_cond,
                            "purchaseDate": a_pdate.strftime("%Y-%m-%d"),
                            "pricePaid": a_price, "marketValue": a_value,
                            "technology": a_tech, "wattage": a_watt, "effectType": a_tech,
                            "trueBypass": a_bypass, "location": a_loc, "notes": a_notes,
                            "imagePath": a_img,
                            "maintenanceLog": asel.get("maintenanceLog", []) if asel else []
                        }
                        if asel:
                            gear[aidx] = new_a
                            st.success(f"Modifiche a {a_brand} {a_model} salvate!")
                        else:
                            gear.append(new_a)
                            st.success(f"{a_type} {a_brand} {a_model} aggiunto!")
                        set_gear(gear)
                        st.session_state.gear_sel_type = a_type
                        st.session_state.show_gear_form = False
                        st.session_state.editing_gear_id = None
                        st.rerun()
                    else:
                        st.error("Inserisci almeno Marca e Modello.")
        st.divider()

    # ─── FILTRI ATTREZZATURA ───
    gf1, gf2 = st.columns([3, 2])
    g_search = gf1.text_input("🔍 Cerca marca/modello/seriale...", "", key="gear_search").lower()
    g_conds = gf2.multiselect("Stato", GEAR_CONDITIONS, default=[], key="gear_cond_filter")

    g_displayed = [a for a in gear if a.get("type") == sel_type]
    if g_search:
        g_displayed = [a for a in g_displayed if g_search in a.get("brand", "").lower()
                       or g_search in a.get("model", "").lower()
                       or g_search in a.get("serialNumber", "").lower()]
    if g_conds:
        g_displayed = [a for a in g_displayed if a.get("condition", "Ottimo") in g_conds]

    if not g_displayed:
        st.info(f"Nessun {sel_type.lower()} in archivio. Aggiungine uno con il pulsante ➕ Aggiungi.")

    for i, a in enumerate(g_displayed):
        a_color = GEAR_TYPE_COLORS.get(a.get("type", "Pedale"), "#C9A96E")
        a_emoji = GEAR_TYPE_EMOJI.get(a.get("type", "Pedale"), "🎛️")
        stagger_class = f"stagger-{(i % 6) + 1}"

        with st.container(border=True):
            st.markdown(f'<div class="{stagger_class}">', unsafe_allow_html=True)
            cimg, cinfo = st.columns([1, 3])
            with cimg:
                ip = resolve_image_path(a.get("imagePath"))
                if not (ip and foto_lente(ip, height=195)):
                    st.markdown(f"""
                    <div style='height:195px; background:linear-gradient(145deg, #141414, #0f0f0f); border-radius:4px; display:flex; align-items:center; justify-content:center; color:#505050; border:1px dashed rgba(192,192,192,0.1);'>
                        <span style="font-size:2.4rem; opacity:0.3;">{a_emoji}</span>
                    </div>""", unsafe_allow_html=True)

            with cinfo:
                tech_label = a.get("technology", "")
                st.markdown(f"""
                <div style="margin-bottom:12px; display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                    <span class="cat-badge" style="background:{a_color}12; color:{a_color}; border-color:{a_color}40;">
                        {a_emoji} {a.get('type','Pedale')}
                    </span>
                    {f'<span class="cat-badge" style="background:rgba(201,169,110,0.08); color:#C9A96E; border-color:rgba(201,169,110,0.3);">{tech_label}</span>' if tech_label else ''}
                    <span style="font-family:'JetBrains Mono',monospace; font-size:0.75rem; color:#505050; letter-spacing:1px;">{a.get('year','') or 'N/D'}</span>
                </div>
                <div style="margin-bottom:14px;">
                    <span style="font-family:'Playfair Display',serif; font-size:1.15rem; color:#F5F0E8; letter-spacing:1px; text-transform:uppercase; font-weight:500;">{a['brand']}</span>
                    <span style="margin:0 8px; color:#C9A96E; font-size:0.9rem;">·</span>
                    <span style="font-family:'Playfair Display',serif; font-size:1.25rem; color:#C9A96E; font-weight:600; letter-spacing:0.5px;">{a['model']}</span>
                </div>
                """, unsafe_allow_html=True)

                a1t, a2t, a3t = st.tabs(["Info & Valore", "Specifiche", "🔧 Log"])
                with a1t:
                    c1, c2 = st.columns(2)
                    c1.write(f"**Seriale:** `{a.get('serialNumber','N/D') or 'N/D'}`")
                    c1.write(f"**Stato:** {a.get('condition','N/D')}")
                    c1.write(f"**Acquisto:** {a.get('purchaseDate','N/D') or 'N/D'}")
                    c2.write(f"**Prezzo:** {fmt_currency(a.get('pricePaid',0))} → **Valore:** {fmt_currency(a.get('marketValue',0))}")
                    if a.get("location"):
                        c2.write(f"**Posizione:** {a.get('location')}")
                    if a.get("notes"):
                        c2.write(f"**Note:** {a.get('notes')}")
                with a2t:
                    if a.get("wattage"):
                        st.write(f"**Potenza / Dettagli:** {a.get('wattage')}")
                    if a.get("trueBypass"):
                        st.write(f"**True Bypass:** {a.get('trueBypass')}")
                    if not a.get("wattage") and not a.get("trueBypass") and not a.get("technology"):
                        st.caption("Nessuna specifica inserita.")
                with a3t:
                    log = a.get("maintenanceLog", [])
                    if log:
                        for entry in sorted(log, key=lambda x: x.get("date", ""), reverse=True):
                            cost_html = f'<br/><span style="color:#C9A96E; font-family:JetBrains Mono,monospace; font-size:0.75rem;">€ {entry.get("cost",0)}</span>' if entry.get('cost') else ''
                            st.markdown(f"""
                            <div style="border-left:2px solid rgba(201,169,110,0.25); padding-left:12px; margin-bottom:10px; animation: slideIn 0.4s ease-out;">
                                <span style="color:#F5F0E8; font-family:'Playfair Display',serif; font-size:0.8rem; letter-spacing:1px;"><b>{entry.get('date')}</b> — {entry.get('type','Intervento').upper()}</span><br/>
                                <span style="color:#707070; font-size:0.78rem;">{entry.get('notes','')}</span>
                                {cost_html}
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.caption("Nessun intervento registrato.")

                    with st.expander("➕ Aggiungi intervento"):
                        with st.form(key=f"gear_log_form_{a['id']}"):
                            l1, l2, l3 = st.columns(3)
                            gl_date = l1.date_input("Data", value=datetime.now().date(), key=f"gld_{a['id']}")
                            gl_type = l2.text_input("Tipo (es. Cambio valvole, Riparazione)", value="Manutenzione", key=f"glt_{a['id']}")
                            gl_cost = l3.number_input("Costo €", 0, value=0, key=f"glc_{a['id']}")
                            gl_notes = st.text_area("Note dettagliate", key=f"gln_{a['id']}")
                            if st.form_submit_button("Aggiungi al log"):
                                a["maintenanceLog"].append({
                                    "date": gl_date.strftime("%Y-%m-%d"),
                                    "type": gl_type,
                                    "cost": gl_cost,
                                    "notes": gl_notes
                                })
                                set_gear(gear)
                                st.success("Intervento aggiunto!")
                                st.rerun()

                b1, b2, b3, b4 = st.columns(4)
                if b1.button("✏️ Modifica", key=f"gedit_{a['id']}"):
                    st.session_state.show_gear_form = True
                    st.session_state.editing_gear_id = a["id"]
                    st.rerun()
                if b2.button("📄 Scheda", key=f"gcard_{a['id']}"):
                    st.download_button("Scarica JSON", data=json.dumps(a, indent=2, ensure_ascii=False),
                                       file_name=f"{a['brand']}_{a['model']}.json", mime="application/json",
                                       key=f"gdl_{a['id']}")
                if b3.button("💭 In Wishlist", key=f"gwish_{a['id']}"):
                    wl = get_wishlist()
                    wl.append({
                        "id": f"w-{int(datetime.now().timestamp())}",
                        "brand": a["brand"], "model": a["model"],
                        "category": a.get("type", "Pedale"),
                        "gearType": a.get("type", "Pedale"),
                        "budget": a.get("marketValue", 0),
                        "priority": "Media", "year": a.get("year", ""),
                        "notes": "Dall'attrezzatura", "imagePath": a.get("imagePath", "")
                    })
                    set_wishlist(wl)
                    st.success("Aggiunto alla wishlist!")
                    st.rerun()
                if b4.button("🗑️ Elimina", key=f"gdel_{a['id']}", type="primary"):
                    if a.get("imagePath") and os.path.exists(a["imagePath"]):
                        try: os.remove(a["imagePath"])
                        except: pass
                    set_gear([x for x in gear if x["id"] != a["id"]])
                    st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
#  TAB 5: BASSMAN VINTAGE AMP
# ═══════════════════════════════════════════════════════════