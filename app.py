"""Guitar Rack & Vault Pro — locale, file unico.
Avvio: streamlit run app.py   |   Streamlit >= 1.41, Pillow.
I dati precedenti in vault_data.json e le foto in uploads sono mantenuti.
"""
import copy
import csv
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import uuid
import zipfile
from datetime import date, datetime

import streamlit as st
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
DB_FILE = ROOT / 'vault_data.json'
UPLOAD_DIR = ROOT / 'uploads'
BACKUP_DIR = ROOT / 'vault_backups'
COLLECTIONS = ('guitars', 'gear', 'wishlist')
TYPES = ['Amplificatore', 'Modeler', 'Pedale']
CATEGORIES = ['Elettrica', 'Acustica', 'Classica', 'Basso', 'Altro']
CONDITIONS = ['Nuovo', 'Mint', 'Ottimo', 'Buono', 'Relic / Usurato', 'Usurato', 'Da riparare', 'Da restaurare']
TECH = {'Amplificatore': ['Valvolare', 'Solid State', 'Ibrido', 'Combo', 'Testata', 'Cabinet'],
        'Modeler': ['Multi-effetto', 'Profiler', 'IR Loader', 'Software/Plugin', 'Amp Modeler'],
        'Pedale': ['Distorsione', 'Overdrive', 'Fuzz', 'Delay', 'Reverb', 'Chorus', 'Modulazione', 'Wah', 'Compressore', 'Boost', 'Tuner', 'Looper', 'Altro']}
BASE_FIELDS = {'brand': 'Marca', 'model': 'Modello', 'year': 'Anno', 'serialNumber': 'Seriale',
               'factory': 'Fabbrica / origine', 'condition': 'Condizioni', 'purchaseDate': 'Data acquisto',
               'seller': 'Venditore', 'location': 'Posizione', 'notes': 'Note'}
GUITAR_FIELDS = {'body': 'Body', 'neckWood': 'Manico / profilo', 'fretboard': 'Tastiera',
                 'pickups': 'Pickup', 'hardware': 'Hardware / ponte', 'tuning': 'Accordatura',
                 'stringBrand': 'Marca / modello corde', 'stringGauge': 'Scalatura corde',
                 'actionBass': 'Action Mi basso (mm al 12° tasto)', 'actionTreble': 'Action Mi cantino (mm al 12° tasto)',
                 'relief': 'Relief (mm, annotare il metodo nelle note)', 'pickupHeight': 'Altezza pickup (mm / descrizione)',
                 'weight': 'Peso (kg)', 'scaleLength': 'Scala (mm)', 'radius': 'Radius (pollici / descrizione)',
                 'fretCount': 'Numero tasti'}
GEAR_FIELDS = {'technology': 'Tecnologia', 'wattage': 'Potenza (W)', 'effectType': 'Tipo effetto',
               'trueBypass': 'True bypass', 'powerSupply': 'Alimentazione', 'firmware': 'Firmware', 'connections': 'Connessioni'}
ALL_LABELS = {**BASE_FIELDS, **GUITAR_FIELDS, **GEAR_FIELDS, 'category': 'Categoria', 'type': 'Tipo',
              'lastSetup': 'Ultimo setup', 'lastStrings': 'Ultimo cambio corde', 'setupInterval': 'Intervallo setup (giorni)',
              'stringsInterval': 'Intervallo cambio corde (giorni)', 'priority': 'Priorità', 'budget': 'Budget',
              'soldDate': 'Data vendita', 'buyer': 'Acquirente', 'saleNotes': 'Note vendita'}
MAX_ZIP = 200 * 1024 * 1024


def uid():
    return uuid.uuid4().hex


def today():
    return date.today().isoformat()


def number(v, default=0.0):
    try:
        n = float(v)
        return n if math.isfinite(n) else default
    except (TypeError, ValueError):
        return default


def euro(v):
    return ('€ ' + f'{number(v):,.2f}').replace(',', 'X').replace('.', ',').replace('X', '.')


def parse_date(v):
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except (ValueError, TypeError):
        return None


def days_since(v):
    d = parse_date(v)
    return (date.today() - d).days if d else None


def date_label(v):
    d = parse_date(v)
    return d.strftime('%d/%m/%Y') if d else 'Data non indicata'


def status(item, field='lastSetup'):
    days = days_since(item.get(field))
    threshold = max(1, int(number(item.get('setupInterval' if field == 'lastSetup' else 'stringsInterval'), 120 if field == 'lastSetup' else 60)))
    if days is None:
        return '⚪ Data non indicata'
    if days < 0:
        return '⚪ Data futura: da verificare'
    if days > threshold:
        return '🔴 Da fare'
    if days >= threshold * .75:
        return '🟡 In scadenza'
    return '🟢 In regola'


def empty_db():
    return {**{k: [] for k in COLLECTIONS}, 'sold': [], 'trash': [], 'settings': {}, 'schemaVersion': 3}


def normalize_db(raw):
    """Migrazione senza perdere campi legacy; id globalmente univoci."""
    if isinstance(raw, list):
        raw = {'guitars': raw}
    if not isinstance(raw, dict):
        raise ValueError('Formato database non valido.')
    db = copy.deepcopy(raw)
    seen = set()
    for key in (*COLLECTIONS, 'sold'):
        items = db.setdefault(key, [])
        if not isinstance(items, list) or any(not isinstance(x, dict) for x in items):
            raise ValueError('Una raccolta contiene elementi non leggibili.')
        for item in items:
            old = str(item.get('id') or '')
            item['id'] = old if old and old not in seen else uid()
            seen.add(item['id'])
            for f in (*BASE_FIELDS, *GUITAR_FIELDS, *GEAR_FIELDS):
                item.setdefault(f, '')
            for f in ('pricePaid', 'marketValue', 'budget'):
                item[f] = max(0, number(item.get(f)))
            item.setdefault('condition', 'Ottimo')
            if not item['condition']:
                item['condition'] = 'Ottimo'
            item.setdefault('category', 'Elettrica')
            if key == 'gear' and item.get('type') not in TYPES:
                item['type'] = 'Pedale'
            item.setdefault('priority', 'Media')
            item.setdefault('imagePath', '')
            photos = item.get('photos')
            if not isinstance(photos, list):
                photos = []
            photos = [str(p) for p in photos if isinstance(p, str) and p]
            if item['imagePath'] and item['imagePath'] not in photos:
                photos.insert(0, item['imagePath'])
            item['photos'] = list(dict.fromkeys(photos))
            logs = item.get('maintenanceLog', [])
            if not isinstance(logs, list) or any(not isinstance(x, dict) for x in logs):
                raise ValueError('Uno storico manutenzione non è leggibile.')
            log_ids = set()
            for log in logs:
                if not log.get('id') or log['id'] in log_ids:
                    log['id'] = uid()
                log_ids.add(log['id'])
                log['cost'] = max(0, number(log.get('cost')))
                # Nei vecchi log "corde" non equivale a un setup completo.
                log.setdefault('kind', 'Cambio corde' if 'cord' in str(log.get('type', '')).lower() else ('Setup completo' if 'setup' in str(log.get('type', '')).lower() else 'Altro'))
            item['maintenanceLog'] = logs
            history = item.get('valueHistory', [])
            if not isinstance(history, list):
                history = []
            item['valueHistory'] = [h for h in history if isinstance(h, dict)]
            history_ids = set()
            for h in item['valueHistory']:
                if not h.get('id') or h['id'] in history_ids:
                    h['id'] = uid()
                history_ids.add(h['id'])
                h['value'] = max(0, number(h.get('value')))
            item.setdefault('lastSetup', '')
            item.setdefault('lastStrings', '')
            item.setdefault('setupInterval', 120)
            item.setdefault('stringsInterval', 60)
    trash = db.setdefault('trash', [])
    if not isinstance(trash, list) or any(not isinstance(x, dict) or not isinstance(x.get('item'), dict) for x in trash):
        raise ValueError('Il cestino non è leggibile.')
    for record in trash:
        record.setdefault('id', uid())
    if not isinstance(db.get('settings'), dict):
        db['settings'] = {}
    if not db['settings'].get('background'):
        legacy_bg = [p for p in UPLOAD_DIR.glob('custom_bg.*') if p.is_file() and p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp')] if UPLOAD_DIR.exists() else []
        if legacy_bg:
            db['settings']['background'] = max(legacy_bg, key=lambda p: p.stat().st_mtime_ns).relative_to(ROOT).as_posix()
            db['settings'].setdefault('backgroundEnabled', False)
    db['schemaVersion'] = 3
    return db


def resolve_image(path):
    """Accetta foto solo nella cartella dell'app; riallinea backup Windows/Mac."""
    if not path:
        return None
    value = str(path).replace('\\', '/')
    candidates = [ROOT / value, UPLOAD_DIR / value.split('/')[-1], ROOT / value.split('/')[-1]]
    for candidate in candidates:
        try:
            p = candidate.resolve()
            p.relative_to(ROOT)
            if p.is_file() and p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'):
                return p
        except (ValueError, OSError):
            pass
    return None


def all_items(db):
    for key in (*COLLECTIONS, 'sold'):
        yield from db.get(key, [])
    for record in db.get('trash', []):
        yield record['item']


def image_paths(db):
    paths = set()
    for item in all_items(db):
        for value in [item.get('imagePath'), *item.get('photos', [])]:
            p = resolve_image(value)
            if p:
                paths.add(p)
    bg = resolve_image(db.get('settings', {}).get('background'))
    if bg:
        paths.add(bg)
    # Comprende anche immagini legacy non ancora collegate.
    if UPLOAD_DIR.exists():
        paths.update(p for p in UPLOAD_DIR.iterdir() if p.is_file() and p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'))
    return sorted(paths)


def backup_bytes(db):
    """Archivio portabile: copia dei dati con riferimenti foto riallineati."""
    payload = copy.deepcopy(db)
    paths = image_paths(db)
    mapping = {str(p): f'uploads/{i:04d}_{p.name}' for i, p in enumerate(paths)}
    def mapped(v):
        p = resolve_image(v)
        return mapping.get(str(p), '') if p else str(v or '')
    for item in all_items(payload):
        item['imagePath'] = mapped(item.get('imagePath'))
        item['photos'] = [mapped(p) for p in item.get('photos', [])]
    payload.setdefault('settings', {})['background'] = mapped(payload.get('settings', {}).get('background'))
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('vault_data.json', json.dumps(payload, ensure_ascii=False, indent=2))
        for p in paths:
            zf.write(p, mapping[str(p)])
    return out.getvalue()


def automatic_backup(reason='sicurezza'):
    BACKUP_DIR.mkdir(exist_ok=True)
    if not DB_FILE.exists():
        return None
    try:
        old = normalize_db(json.loads(DB_FILE.read_text(encoding='utf-8')))
    except Exception:
        # Protegge comunque il file originale, senza sostituirlo.
        target = BACKUP_DIR / f'{datetime.now():%Y%m%d_%H%M%S_%f}_originale.json'
        target.write_bytes(DB_FILE.read_bytes())
        return target
    name = f'{datetime.now():%Y%m%d_%H%M%S_%f}_{reason}.zip'
    target = BACKUP_DIR / name
    target.write_bytes(backup_bytes(old))
    # Rotazione: conserva i 20 archivi più recenti.
    for p in sorted(BACKUP_DIR.glob('*.zip'), reverse=True)[20:]:
        p.unlink()
    return target


def atomic_json(payload):
    ROOT.mkdir(exist_ok=True)
    tmp = ROOT / f'.vault-{uid()}.tmp'
    try:
        with tmp.open('w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, DB_FILE)
    finally:
        if tmp.exists():
            tmp.unlink()


def revision():
    return hashlib.sha256(DB_FILE.read_bytes()).hexdigest() if DB_FILE.exists() else ''


def load_db():
    if not DB_FILE.exists():
        payload = empty_db()
        atomic_json(payload)
        return payload
    return normalize_db(json.loads(DB_FILE.read_text(encoding='utf-8')))


def commit(db, reason='modifica', protect=False):
    """Scrive prima su disco; aggiorna la sessione solo dopo il successo."""
    try:
        if revision() != st.session_state.get('disk_revision', revision()):
            st.error('I dati sono cambiati in un’altra finestra. Ricarica la pagina prima di salvare.')
            return False
        clean = normalize_db(db)
        if protect:
            automatic_backup(reason)
        atomic_json(clean)
        st.session_state.db = clean
        st.session_state.disk_revision = revision()
        st.session_state.pop('prepared_backup', None)
        for key in list(st.session_state.keys()):
            if key.startswith(('sheet_', 'sold_sheet_')):
                st.session_state.pop(key, None)
        st.session_state.flash = 'Operazione salvata.'
        return True
    except Exception:
        st.error('Non è stato possibile salvare. I dati precedenti non sono stati sostituiti: verifica lo spazio e i permessi della cartella.')
        return False


def save_photo(upload, item_id):
    UPLOAD_DIR.mkdir(exist_ok=True)
    raw = upload.getvalue()
    if len(raw) > 25 * 1024 * 1024:
        raise ValueError('Foto troppo grande: massimo 25 MB per immagine.')
    with Image.open(io.BytesIO(raw)) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((2400, 2400))
        filename = UPLOAD_DIR / f'{item_id}_{uid()}.jpg'
        im.save(filename, 'JPEG', quality=90, optimize=True)
    return filename.relative_to(ROOT).as_posix()


def inspect_backup(data):
    if len(data) > MAX_ZIP:
        raise ValueError('Backup troppo grande: massimo 200 MB.')
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        entries = zf.infolist()
        if len(entries) > 5000 or sum(e.file_size for e in entries) > 600 * 1024 * 1024:
            raise ValueError('Backup troppo grande dopo la decompressione.')
        names = [e.filename for e in entries if not e.is_dir()]
        jname = next((n for n in names if n.replace('\\', '/').split('/')[-1] == 'vault_data.json'), None)
        if not jname:
            raise ValueError('Manca vault_data.json nel backup.')
        db = normalize_db(json.loads(zf.read(jname)))
        photo_entries = [n for n in names if Path(n).suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp')]
        for n in photo_entries:
            if zf.getinfo(n).file_size > 25 * 1024 * 1024:
                raise ValueError('Il backup contiene una foto troppo grande.')
            with Image.open(io.BytesIO(zf.read(n))) as im:
                im.verify()
        return db, photo_entries


def restore_backup(data):
    # Tutta la validazione avviene prima della modifica dei dati/foto.
    try:
        db, names = inspect_backup(data)
        if revision() != st.session_state.disk_revision:
            st.error('Ricarica la pagina: il database è cambiato in un’altra finestra.')
            return False
        automatic_backup('prima_ripristino')
        UPLOAD_DIR.mkdir(exist_ok=True)
        created = []
        by_name = {}
        by_base = {}
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for n in names:
                base = n.replace('\\', '/').split('/')[-1]
                if base in by_base:
                    raise ValueError('Il backup contiene nomi foto duplicati: usa un backup generato dalla nuova app.')
                target = UPLOAD_DIR / f'restore_{uid()}{Path(base).suffix.lower()}'
                target.write_bytes(zf.read(n))
                created.append(target)
                by_name[n.replace('\\', '/')] = target.relative_to(ROOT).as_posix()
                by_base[base] = target.relative_to(ROOT).as_posix()
        def relink(v):
            v = str(v or '').replace('\\', '/')
            return by_name.get(v, by_base.get(v.split('/')[-1], v))
        for item in all_items(db):
            item['imagePath'] = relink(item.get('imagePath'))
            item['photos'] = [relink(p) for p in item.get('photos', [])]
        db['settings']['background'] = relink(db['settings'].get('background'))
        if not commit(db, 'ripristino'):
            for p in created:
                p.unlink(missing_ok=True)
            return False
        st.session_state.flash = f"Ripristino completato: {len(db['guitars'])} chitarre, {len(db['gear'])} pezzi attrezzatura, {len(db['wishlist'])} desideri e {len(names)} foto. Backup precedente conservato."
        return True
    except Exception:
        for p in locals().get('created', []):
            p.unlink(missing_ok=True)
        st.error('Ripristino non eseguito: archivio non valido, incompleto o troppo grande. Il database precedente è rimasto al suo posto.')
        return False


def costs(item):
    return number(item.get('pricePaid')) + sum(number(x.get('cost')) for x in item.get('maintenanceLog', []))


def title(item):
    return f"{item.get('brand', '')} {item.get('model', '')}".strip() or 'Senza nome'


def recompute_dates(item, fields=('lastSetup', 'lastStrings')):
    # Le date legacy/manuali vengono conservate separatamente dal log.
    for field, kind in [('lastSetup', 'Setup completo'), ('lastStrings', 'Cambio corde')]:
        if field not in fields:
            continue
        candidates = [parse_date(item.get('_manual_' + field))]
        candidates += [parse_date(e.get('date')) for e in item.get('maintenanceLog', []) if e.get('kind') == kind]
        valid = [d for d in candidates if d]
        item[field] = max(valid).isoformat() if valid else ''



def esc(value):
    return html.escape(str(value if value is not None else ''), quote=True)


def html_table(columns, rows):
    head = ''.join(f'<th>{esc(c)}</th>' for c in columns)
    body = ''.join('<tr>' + ''.join(f'<td>{esc(r.get(c, ""))}</td>' for c in columns) + '</tr>' for r in rows)
    return ('<div style="overflow:auto;border:1px solid #3a3f45;border-radius:6px;margin:8px 0 16px;">'
            '<table style="width:100%;border-collapse:collapse;font-size:.82rem;color:#e8e8e8;">'
            '<thead><tr style="background:#24282c;">' + head + '</tr></thead><tbody>' + body + '</tbody></table></div>'
            '<style>[data-testid="stMarkdownContainer"] table th{padding:8px;text-align:left;color:#d5b77b}'
            '[data-testid="stMarkdownContainer"] table td{padding:7px 8px;border-top:1px solid #35393e;color:#e8e8e8}</style>')


def bar_chart_html(rows, label, value, money=False):
    if not rows:
        return ''
    top = max(number(r.get(value)) for r in rows) or 1
    out = ['<div style="margin:10px 0 18px;">']
    for r in rows:
        val = number(r.get(value))
        pct = val / top * 100
        shown = euro(val) if money else f'{int(val)}'
        out.append('<div style="display:flex;justify-content:space-between;font-size:.78rem;color:#cfcfcf;margin:6px 0 3px;">'
                   f'<span>{esc(r.get(label))}</span><span>{esc(shown)}</span></div>'
                   '<div style="height:8px;background:#24282c;border-radius:4px;overflow:hidden;">'
                   f'<div style="width:{pct:.1f}%;height:100%;background:#b58d47;"></div></div>')
    out.append('</div>')
    return ''.join(out)


def line_chart_html(points):
    """Grafico SVG passivo: nessuno script, nessuna libreria esterna."""
    points = [(parse_date(d), number(v)) for d, v in points]
    points = [(d, v) for d, v in points if d]
    if not points:
        return ''
    points.sort()
    values = [v for _, v in points]
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    width, height, pad = 620, 190, 34
    step = (width - 2 * pad) / max(1, len(points) - 1)
    coords = []
    for i, (_, v) in enumerate(points):
        coords.append((pad + i * step, height - pad - (v - lo) / span * (height - 2 * pad)))
    path = ' '.join(f'{x:.1f},{y:.1f}' for x, y in coords)
    circles = ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#d5b77b"><title>{esc(euro(v))} · {esc(date_label(d))}</title></circle>' for (d, v), (x, y) in zip(points, coords))
    labels = f'<text x="2" y="{height-pad}" fill="#8c8c8c" font-size="10">min {esc(euro(lo))}</text><text x="2" y="14" fill="#8c8c8c" font-size="10">max {esc(euro(hi))}</text>'
    return (f'<div style="overflow:auto;"><svg viewBox="0 0 {width} {height}" role="img" aria-label="Storico delle valutazioni" style="width:100%;max-width:760px;background:#1a1d20;border:1px solid #3a3f45;border-radius:6px;">'
            f'<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#3a3f45"/>'
            f'<polyline points="{path}" fill="none" stroke="#d5b77b" stroke-width="2"/>{circles}{labels}'
            f'<text x="{pad}" y="{height-10}" fill="#8c8c8c" font-size="10">{esc(date_label(points[0][0]))}</text>'
            f'<text x="{width-pad}" y="{height-10}" text-anchor="end" fill="#8c8c8c" font-size="10">{esc(date_label(points[-1][0]))}</text></svg></div>')

def sheet_zip(item):
    """Scheda HTML passiva, con foto relative nello stesso archivio."""
    esc = lambda v: html.escape(str(v if v is not None else ''), quote=True)
    photos = []
    for value in [item.get('imagePath'), *item.get('photos', [])]:
        p = resolve_image(value)
        if p and p not in photos:
            photos.append(p)
    rows = []
    for key, label in ALL_LABELS.items():
        value = item.get(key)
        if value not in ('', None):
            if key in ('lastSetup', 'lastStrings', 'purchaseDate', 'soldDate'):
                value = date_label(value)
            rows.append(f'<tr><th>{esc(label)}</th><td>{esc(value)}</td></tr>')
    for label, value in [('Prezzo pagato', euro(item.get('pricePaid'))), ('Valore stimato manuale', euro(item.get('marketValue'))), ('Costo totale', euro(costs(item)))]:
        rows.append(f'<tr><th>{esc(label)}</th><td>{esc(value)}</td></tr>')
    if 'salePrice' in item:
        rows.append(f'<tr><th>Prezzo vendita</th><td>{esc(euro(item.get("salePrice")))}</td></tr>')
        rows.append(f'<tr><th>Risultato vendita meno costi</th><td>{esc(euro(number(item.get("salePrice")) - costs(item)))}</td></tr>')
    logs = ''.join(f"<tr><td>{esc(date_label(e.get('date')))}</td><td>{esc(e.get('type'))}</td><td>{esc(euro(e.get('cost')))}</td><td>{esc(e.get('notes'))}</td></tr>" for e in sorted(item.get('maintenanceLog', []), key=lambda e: e.get('date', ''), reverse=True))
    history = ''.join(f"<tr><td>{esc(date_label(h.get('date')))}</td><td>{esc(euro(h.get('value')))}</td><td>{esc(h.get('notes', ''))}</td></tr>" for h in item.get('valueHistory', []))
    figures = ''.join(f'<figure><img src="foto_{i}.jpg" alt="Foto {i+1}"><figcaption>Foto {i+1}</figcaption></figure>' for i in range(len(photos)))
    doc = f'''<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{esc(title(item))}</title>
<style>body{{font:15px Georgia,serif;color:#222;max-width:1000px;margin:30px auto;padding:16px}}table{{border-collapse:collapse;width:100%;margin-bottom:24px}}td,th{{border:1px solid #ccc;padding:8px;text-align:left;white-space:pre-wrap;overflow-wrap:anywhere}}th{{width:35%;background:#eee}}figure{{display:inline-block;width:43%;vertical-align:top;margin:2%}}img{{max-width:100%;max-height:400px}}tr,figure{{break-inside:avoid}}@media print{{body{{margin:0;padding:0}}}}</style></head><body>
<h1>{esc(title(item))}</h1><p>Scheda del {esc(date_label(today()))}. Valori stimati manualmente, non quotazioni certificate.</p>
<p>Per stampare o salvare in PDF: premi Ctrl+P (Mac: Cmd+P).</p>{figures}<h2>Informazioni e specifiche</h2><table>{''.join(rows)}</table>
<h2>Manutenzione</h2><table><tr><th>Data</th><th>Intervento</th><th>Costo</th><th>Note</th></tr>{logs}</table>
<h2>Storico valutazioni manuali</h2><table><tr><th>Data</th><th>Stima</th><th>Note</th></tr>{history}</table></body></html>'''
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('scheda.html', doc)
        zf.writestr('LEGGIMI.txt', 'Estrai tutto il file ZIP. Apri scheda.html. Premi Ctrl+P (Mac Cmd+P) per stampare o salvare in PDF. Mantieni le foto nella stessa cartella della scheda.')
        for i, p in enumerate(photos):
            with Image.open(p) as im:
                b = io.BytesIO()
                ImageOps.exif_transpose(im).convert('RGB').save(b, 'JPEG', quality=90)
                zf.writestr(f'foto_{i}.jpg', b.getvalue())
    return out.getvalue()


def csv_bytes(items):
    out = io.StringIO()
    fields = ['brand', 'model', 'category', 'type', 'serialNumber', 'pricePaid', 'marketValue', 'totalCost', 'lastSetup', 'lastStrings']
    writer = csv.DictWriter(out, fieldnames=fields, delimiter=';')
    writer.writeheader()
    for item in items:
        row = {k: item.get(k, '') for k in fields}
        row['totalCost'] = costs(item)
        for k, value in row.items():
            if isinstance(value, str) and value.startswith(('=', '+', '-', '@')):
                row[k] = "'" + value
        writer.writerow(row)
    return ('\ufeff' + out.getvalue()).encode('utf-8')


@st.cache_data(show_spinner=False, max_entries=150)
def preview_photo(path, mtime):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((1000, 1000))
        out = io.BytesIO()
        im.save(out, 'JPEG', quality=82)
        return out.getvalue()


def photo(item, multiple=False, scope='summary'):
    values = [item.get('imagePath'), *item.get('photos', [])]
    paths = list(dict.fromkeys(p for p in (resolve_image(v) for v in values) if p))
    if not paths:
        st.caption('📷 Nessuna foto disponibile')
        return
    for i, p in enumerate(paths if multiple else paths[:1]):
        try:
            data = preview_photo(str(p), p.stat().st_mtime_ns)
            with st.container(key=f"photo_{scope}_{item['id']}_{i}"):
                st.image(data, use_container_width=True)
                with st.container(key=f"lenscopy_{scope}_{item['id']}_{i}"):
                    st.image(data, use_container_width=True)
                # Griglia CSS passiva: la lente segue la zona puntata, senza script.
                cells = ''.join(f'<span class="lens-p{r}-{c}"></span>' for r in range(10) for c in range(10))
                st.markdown('<div class="lens-grid">' + cells + '</div>', unsafe_allow_html=True)
            st.caption(f'Foto {i+1} — lente 200% al passaggio del mouse / tocco')
        except Exception:
            st.caption('Foto non leggibile: sostituiscila dalla scheda.')


def confirmation(label, key):
    """Prima spunta consapevole, poi conferma finale: nessuna cancellazione al primo click."""
    accepted = st.checkbox('Ho verificato e voglio procedere', key=key + '_check')
    return st.button(label, key=key + '_confirm', disabled=not accepted, type='primary')


def mark_trash(collection, item):
    db = copy.deepcopy(st.session_state.db)
    db[collection] = [x for x in db[collection] if x['id'] != item['id']]
    db['trash'].append({'id': uid(), 'collection': collection, 'deletedAt': today(), 'item': copy.deepcopy(item)})
    return commit(db, 'prima_eliminazione', protect=True)


def field_text(label, key, item, name):
    return st.text_input(label, value=str(item.get(name) or ''), key=key + '_' + name)


def optional_date(label, value, key):
    return st.date_input(label, value=parse_date(value), min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), key=key)


def select_existing(label, options, value, key):
    opts = list(options)
    if value and value not in opts:
        opts.append(value)
    return st.selectbox(label, opts, index=opts.index(value) if value in opts else 0, key=key)


def edit_form(collection, original=None):
    item = copy.deepcopy(original or {})
    item.setdefault('id', st.session_state.get('editor', {}).get('draft_id') or uid())
    key = 'edit_' + collection + '_' + item['id']
    st.subheader('✏️ Modifica ' + title(item) if original else '➕ Nuovo elemento')
    if st.button('Chiudi senza salvare', key=key + '_close'):
        st.session_state.pop('editor', None)
        st.rerun()
    with st.form(key):
        c1, c2 = st.columns(2)
        item['brand'] = c1.text_input('Marca *', value=str(item.get('brand', '')))
        item['model'] = c2.text_input('Modello *', value=str(item.get('model', '')))
        if collection == 'gear':
            item['type'] = select_existing('Tipo attrezzatura', TYPES, item.get('type') or (st.session_state.get('gear_type') if st.session_state.get('gear_type') in TYPES else TYPES[0]), key + '_type')
        else:
            opts = CATEGORIES + TYPES if collection == 'wishlist' else CATEGORIES
            item['category'] = select_existing('Categoria', opts, item.get('category', 'Elettrica'), key + '_category')
        item['year'] = field_text('Anno (facoltativo)', key, item, 'year')
        if collection == 'wishlist':
            item['budget'] = st.number_input('Budget €', min_value=0.0, value=number(item.get('budget')), step=10.0)
            item['priority'] = select_existing('Priorità', ['Alta', 'Media', 'Bassa'], item.get('priority', 'Media'), key + '_priority')
            item['notes'] = st.text_area('Note / link', value=str(item.get('notes', '')))
            item['gearType'] = item['category'] if item['category'] in TYPES else 'Chitarra'
        else:
            a, b, c = st.columns(3)
            item['condition'] = select_existing('Condizioni', CONDITIONS, item.get('condition', 'Ottimo'), key + '_condition')
            item['pricePaid'] = a.number_input('Prezzo pagato €', min_value=0.0, value=number(item.get('pricePaid')), step=10.0)
            old_value = number(item.get('marketValue'))
            item['marketValue'] = b.number_input('Valore attuale stimato €', min_value=0.0, value=old_value, step=10.0)
            valuation_date = c.date_input('Data valutazione', value=date.today(), max_value=date.today())
            valuation_note = st.text_input('Fonte / note della stima (manuale)', value='')
            st.caption('La stima non proviene da quotazioni online. Ogni variazione viene registrata nello storico.')
            for name, label in BASE_FIELDS.items():
                if name in ('brand', 'model', 'year', 'condition', 'notes', 'purchaseDate'):
                    continue
                item[name] = field_text(label, key, item, name)
            purchased = optional_date('Data acquisto (facoltativa)', item.get('purchaseDate'), key + '_purchase')
            item['purchaseDate'] = purchased.isoformat() if purchased else ''
            st.markdown('#### Specifiche tecniche')
            for name, label in (GUITAR_FIELDS if collection == 'guitars' else GEAR_FIELDS).items():
                item[name] = field_text(label, key, item, name)
            if collection == 'gear':
                st.caption('Tecnologie possibili: ' + ', '.join(TECH.get(item.get('type'), [])))
            if collection == 'guitars':
                st.markdown('#### Date e scadenze separate')
                setup = optional_date('Ultimo setup completo (lascia vuoto se sconosciuto)', item.get('lastSetup'), key + '_setup')
                strings = optional_date('Ultimo cambio corde (lascia vuoto se sconosciuto)', item.get('lastStrings'), key + '_strings')
                item['lastSetup'] = setup.isoformat() if setup else ''
                item['lastStrings'] = strings.isoformat() if strings else ''
                for field in ('lastSetup', 'lastStrings'):
                    if not original or item[field] != original.get(field, ''):
                        item['_manual_' + field] = item[field]
                    else:
                        item.setdefault('_manual_' + field, original.get(field, ''))
                a, b = st.columns(2)
                item['setupInterval'] = a.number_input('Intervallo setup (giorni)', min_value=1, max_value=3650, value=max(1, min(3650, int(number(item.get('setupInterval'), 120)))))
                item['stringsInterval'] = b.number_input('Intervallo cambio corde (giorni)', min_value=1, max_value=3650, value=max(1, min(3650, int(number(item.get('stringsInterval'), 60)))))
            item['notes'] = st.text_area('Note', value=str(item.get('notes', '')))
        st.markdown('#### Fotografie')
        existing = list(dict.fromkeys([p for p in [item.get('imagePath'), *item.get('photos', [])] if p]))
        removed = st.multiselect('Rimuovi foto dalla scheda (il file resta nel backup)', existing, format_func=lambda p: str(p).replace('\\', '/').split('/')[-1], key=key + '_remove')
        cover = st.selectbox('Foto principale', ['Prima disponibile'] + existing, format_func=lambda p: str(p).replace('\\', '/').split('/')[-1], key=key + '_cover')
        uploads = st.file_uploader('Aggiungi foto: fronte, retro, seriale, dettagli (max 25 MB ciascuna)', type=['jpg', 'jpeg', 'png', 'webp'], accept_multiple_files=True, key=key + '_photos')
        if st.form_submit_button('💾 Salva', type='primary'):
            if not item['brand'].strip() or not item['model'].strip():
                st.error('Inserisci almeno marca e modello.')
                return
            if collection == 'guitars' and any(parse_date(item.get(f)) and parse_date(item[f]) > date.today() for f in ('lastSetup', 'lastStrings')):
                st.error('Le date dell’ultimo setup e cambio corde non possono essere future.')
                return
            created = []
            try:
                item['photos'] = [p for p in existing if p not in removed]
                for upload in uploads or []:
                    p = save_photo(upload, item['id'])
                    created.append(ROOT / p)
                    item['photos'].append(p)
                item['imagePath'] = cover if cover in item['photos'] else (item['photos'][0] if item['photos'] else '')
                if collection != 'wishlist':
                    history = item.setdefault('valueHistory', [])
                    if not history or item['marketValue'] != old_value:
                        history.append({'id': uid(), 'date': valuation_date.isoformat(), 'value': item['marketValue'], 'notes': valuation_note or 'Stima inserita nella scheda'})
                        item['marketValue'] = max(enumerate(history), key=lambda pair: (pair[1].get('date', ''), pair[0]))[1]['value']
                db = copy.deepcopy(st.session_state.db)
                if original:
                    db[collection] = [item if x['id'] == original['id'] else x for x in db[collection]]
                else:
                    db[collection].append(item)
                if commit(db):
                    st.session_state.pop('editor', None)
                    st.rerun()
                else:
                    for p in created:
                        p.unlink(missing_ok=True)
            except (ValueError, OSError, Image.DecompressionBombError):
                for p in created:
                    p.unlink(missing_ok=True)
                st.error('Foto non valida o troppo grande. Nessuna modifica salvata: prova con un JPG/PNG più piccolo.')


def log_editor(collection, original):
    key = original['id']
    logs = original.get('maintenanceLog', [])
    st.caption('Setup completo e cambio corde hanno scadenze separate. Puoi correggere anche gli interventi passati.')
    for e in sorted(logs, key=lambda x: x.get('date', ''), reverse=True):
        st.write(f"{date_label(e.get('date'))} · {e.get('type', 'Intervento')} · {euro(e.get('cost'))}")
        if e.get('notes'):
            st.text(e['notes'])
    choices = ['new'] + [e['id'] for e in logs]
    selected = st.selectbox('Aggiungi o modifica un intervento', choices, key='log_select_' + key,
                            format_func=lambda v: '➕ Nuovo intervento' if v == 'new' else next((f"{date_label(e.get('date'))} — {e.get('type')}" for e in logs if e['id'] == v), v))
    entry = next((e for e in logs if e['id'] == selected), {})
    with st.form('log_form_' + key + '_' + selected):
        d = optional_date('Data intervento', entry.get('date', today()), 'log_date_' + key + selected)
        kind = select_existing('Categoria intervento', ['Setup completo', 'Cambio corde', 'Modifica / upgrade', 'Riparazione', 'Altro'], entry.get('kind', 'Setup completo' if collection == 'guitars' else 'Altro'), 'kind_' + key + selected)
        label = st.text_input('Descrizione intervento', value=str(entry.get('type', '')))
        cost = st.number_input('Costo €', min_value=0.0, value=number(entry.get('cost')), step=1.0)
        notes = st.text_area('Note intervento', value=str(entry.get('notes', '')))
        if st.form_submit_button('Salva intervento'):
            if not d or d > date.today():
                st.error('Inserisci una data valida, non futura.')
                return
            item = copy.deepcopy(original)
            for field in ('lastSetup', 'lastStrings'):
                item.setdefault('_manual_' + field, item.get(field, ''))
            log = {'id': entry.get('id', uid()), 'date': d.isoformat(), 'kind': kind, 'type': label.strip() or kind, 'cost': cost, 'notes': notes}
            item['maintenanceLog'] = [log if e['id'] == selected else e for e in logs] if selected != 'new' else logs + [log]
            if collection == 'guitars':
                recompute_dates(item)
            db = copy.deepcopy(st.session_state.db)
            db[collection] = [item if x['id'] == item['id'] else x for x in db[collection]]
            if commit(db):
                st.rerun()
    if selected != 'new':
        with st.expander('🗑️ Elimina questo intervento'):
            if confirmation('Conferma eliminazione intervento', 'log_delete_' + key + selected):
                item = copy.deepcopy(original)
                for field in ('lastSetup', 'lastStrings'):
                    item.setdefault('_manual_' + field, item.get(field, ''))
                item['maintenanceLog'] = [e for e in logs if e['id'] != selected]
                if collection == 'guitars':
                    recompute_dates(item)
                db = copy.deepcopy(st.session_state.db)
                db[collection] = [item if x['id'] == item['id'] else x for x in db[collection]]
                if commit(db, 'prima_eliminazione_log', protect=True):
                    st.rerun()


def valuation_editor(collection, original):
    history = original.get('valueHistory', [])
    st.caption('Valutazioni manuali: nessuna quotazione di mercato viene scaricata.')
    if history:
        st.markdown(html_table(['Data', 'Valore', 'Note'], [{'Data': date_label(h.get('date')), 'Valore': euro(h.get('value')), 'Note': h.get('notes', '')} for h in sorted(history, key=lambda h: h.get('date', ''))]), unsafe_allow_html=True)
    with st.form('value_' + original['id']):
        d = st.date_input('Data della stima', value=date.today(), max_value=date.today())
        value = st.number_input('Valore stimato €', min_value=0.0, value=number(original.get('marketValue')), step=10.0)
        notes = st.text_input('Fonte / note della valutazione')
        if st.form_submit_button('Registra valutazione'):
            db = copy.deepcopy(st.session_state.db)
            item = next(x for x in db[collection] if x['id'] == original['id'])
            item['valueHistory'].append({'id': uid(), 'date': d.isoformat(), 'value': value, 'notes': notes})
            newest = max(enumerate(item['valueHistory']), key=lambda pair: (pair[1].get('date', ''), pair[0]))[1]
            item['marketValue'] = newest['value']
            if commit(db):
                st.rerun()

    if history:
        with st.expander('Correggi una valutazione già registrata'):
            history_ids = [str(h.get('id') or i) for i, h in enumerate(history)]
            chosen = st.selectbox('Valutazione da correggere', history_ids, key='vcorrect_' + original['id'], format_func=lambda v: next((date_label(h.get('date')) + ' · ' + euro(h.get('value')) for i, h in enumerate(history) if str(h.get('id') or i) == v), v))
            index = history_ids.index(chosen)
            entry = history[index]
            with st.form('vcorrect_form_' + original['id'] + chosen):
                d = optional_date('Data corretta della stima', entry.get('date'), 'vcorrect_date_' + original['id'] + chosen)
                value = st.number_input('Stima corretta €', min_value=0.0, value=number(entry.get('value')))
                notes = st.text_input('Note corrette', value=str(entry.get('notes', '')))
                if st.form_submit_button('Salva correzione valutazione'):
                    if not d or d > date.today():
                        st.error('Inserisci una data valida, non futura.')
                        return
                    candidate = copy.deepcopy(st.session_state.db)
                    item = next(x for x in candidate[collection] if x['id'] == original['id'])
                    item['valueHistory'][index] = {'id': entry.get('id', uid()), 'date': d.isoformat(), 'value': value, 'notes': notes}
                    item['marketValue'] = max(enumerate(item['valueHistory']), key=lambda pair: (pair[1].get('date', ''), pair[0]))[1]['value']
                    if commit(candidate):
                        st.rerun()
            if confirmation('Elimina questa valutazione', 'vdelete_' + original['id'] + chosen):
                candidate = copy.deepcopy(st.session_state.db)
                item = next(x for x in candidate[collection] if x['id'] == original['id'])
                item['valueHistory'].pop(index)
                if item['valueHistory']:
                    item['marketValue'] = max(enumerate(item['valueHistory']), key=lambda pair: (pair[1].get('date', ''), pair[0]))[1]['value']
                # Se lo storico diventa vuoto si mantiene la stima corrente, senza inventarne una.
                if commit(candidate, 'prima_eliminazione_stima', protect=True):
                    st.rerun()


def sale_form(collection, original):
    st.caption('La vendita sposta lo strumento nell’archivio Venduti, conservando foto e storico.')
    with st.form('sale_' + original['id']):
        d = st.date_input('Data vendita', value=date.today(), max_value=date.today())
        price = st.number_input('Prezzo di vendita €', min_value=0.0, value=number(original.get('marketValue')), step=10.0)
        buyer = st.text_input('Acquirente (facoltativo)')
        notes = st.text_area('Note vendita')
        accepted = st.checkbox('Confermo che questo strumento è stato venduto')
        if st.form_submit_button('Conferma e archivia vendita'):
            if not accepted:
                st.warning('Spunta la conferma prima di archiviare.')
                return
            db = copy.deepcopy(st.session_state.db)
            item = copy.deepcopy(original)
            item.update({'soldDate': d.isoformat(), 'salePrice': price, 'buyer': buyer, 'saleNotes': notes, 'sourceCollection': collection})
            db['sold'].append(item)
            db[collection] = [x for x in db[collection] if x['id'] != item['id']]
            if commit(db, 'prima_vendita', protect=True):
                st.rerun()


def purchase_form(original):
    with st.form('purchase_' + original['id']):
        price = st.number_input('Prezzo effettivamente pagato €', min_value=0.0, value=number(original.get('budget')), step=10.0)
        d = st.date_input('Data acquisto', value=date.today(), max_value=date.today())
        seller = st.text_input('Venditore')
        condition = st.selectbox('Condizioni reali', CONDITIONS, index=2)
        notes = st.text_area('Note sull’acquisto')
        accepted = st.checkbox('Confermo l’acquisto e il trasferimento nella collezione')
        if st.form_submit_button('🛒 Conferma acquisto'):
            if not accepted:
                st.warning('Spunta la conferma prima di procedere.')
                return
            db = copy.deepcopy(st.session_state.db)
            item = copy.deepcopy(original)
            category = item.get('category', 'Elettrica')
            target = 'gear' if category in TYPES else 'guitars'
            item['id'] = uid()
            item.update({'pricePaid': price, 'marketValue': price, 'purchaseDate': d.isoformat(), 'seller': seller,
                         'condition': condition, 'notes': (str(original.get('notes', '')) + '\n' + notes).strip(),
                         'maintenanceLog': [], 'lastSetup': '', 'lastStrings': '',
                         'valueHistory': [{'id': uid(), 'date': d.isoformat(), 'value': price, 'notes': 'Valore iniziale impostato al prezzo di acquisto; da verificare.'}]})
            if target == 'gear':
                item['type'] = category
            db[target].append(item)
            db['wishlist'] = [x for x in db['wishlist'] if x['id'] != original['id']]
            if commit(db, 'prima_acquisto', protect=True):
                st.rerun()


def detail(collection, item):
    tabs = st.tabs(['Scheda', 'Foto', 'Manutenzione', 'Valutazioni', 'Azioni'])
    with tabs[0]:
        labels = {**BASE_FIELDS, **(GUITAR_FIELDS if collection == 'guitars' else GEAR_FIELDS)}
        st.markdown(html_table(['Campo', 'Valore'], [{'Campo': label, 'Valore': str(item.get(key) or 'Non indicato')} for key, label in labels.items()]), unsafe_allow_html=True)
        a, b, c = st.columns(3)
        a.metric('Acquisto', euro(item.get('pricePaid')))
        b.metric('Valore stimato', euro(item.get('marketValue')))
        c.metric('Acquisto + interventi', euro(costs(item)))
        if st.button('Prepara scheda stampabile', key='sheet_prepare_' + item['id']):
            try:
                st.session_state['sheet_' + item['id']] = sheet_zip(item)
            except Exception:
                st.error('Una foto non è leggibile: sostituiscila per completare la scheda.')
        if st.session_state.get('sheet_' + item['id']):
            st.download_button('📄 Scarica scheda stampabile e foto', st.session_state['sheet_' + item['id']], file_name='scheda_' + item['id'][:8] + '.zip', mime='application/zip', key='sheet_dl_' + item['id'])
            st.caption('Estrai tutto lo ZIP, apri scheda.html e premi Ctrl+P (Mac Cmd+P). Puoi scegliere “Salva in PDF”.')
        st.download_button('Scarica dati JSON', json.dumps(item, ensure_ascii=False, indent=2), file_name='strumento_' + item['id'][:8] + '.json', mime='application/json', key='json_' + item['id'])
    with tabs[1]:
        photo(item, multiple=True, scope='detail')
    with tabs[2]:
        log_editor(collection, item)
    with tabs[3]:
        valuation_editor(collection, item)
    with tabs[4]:
        if collection == 'guitars':
            a, b = st.columns(2)
            for col, kind, field, label in [(a, 'Setup completo', 'lastSetup', '🔄 Setup completo oggi'), (b, 'Cambio corde', 'lastStrings', '🎵 Cambio corde oggi')]:
                if col.button(label, key='quick_' + field + item['id']):
                    candidate = copy.deepcopy(st.session_state.db)
                    current = next(x for x in candidate[collection] if x['id'] == item['id'])
                    current.setdefault('_manual_' + field, current.get(field, ''))
                    current['maintenanceLog'].append({'id': uid(), 'date': today(), 'kind': kind, 'type': kind, 'cost': 0, 'notes': 'Registrato con pulsante rapido; correggibile nel log.'})
                    recompute_dates(current, (field,))
                    if commit(candidate):
                        st.rerun()
        if st.button('✏️ Modifica scheda', key='edit_button_' + item['id']):
            st.session_state.editor = {'collection': collection, 'id': item['id']}
            st.rerun()
        with st.expander('🗑️ Sposta nel cestino'):
            st.write('Foto e storico restano recuperabili. Viene creato un backup automatico.')
            if confirmation('Conferma spostamento nel cestino', 'trash_' + item['id']):
                if mark_trash(collection, item):
                    st.rerun()
        with st.expander('💶 Registra vendita'):
            sale_form(collection, item)


def inventory(collection):
    editor = st.session_state.get('editor')
    if editor and editor['collection'] == collection:
        item = next((x for x in st.session_state.db[collection] if x['id'] == editor.get('id')), None)
        edit_form(collection, item)
        return
    if st.button('➕ Aggiungi ' + ('chitarra' if collection == 'guitars' else 'attrezzatura' if collection == 'gear' else 'desiderio'), key='add_' + collection, type='primary'):
        st.session_state.editor = {'collection': collection, 'id': None, 'draft_id': uid()}
        st.rerun()
    items = st.session_state.db[collection]
    c1, c2, c3 = st.columns([2, 2, 1.4])
    query = c1.text_input('🔍 Cerca marca, modello, seriale o note', key='search_' + collection).strip().casefold()
    if collection == 'gear':
        kind = c2.selectbox('Tipo attrezzatura', ['Tutti'] + TYPES, key='gear_type')
        items = [x for x in items if kind == 'Tutti' or x.get('type') == kind]
    else:
        cats = c2.multiselect('Categorie', CATEGORIES + (TYPES if collection == 'wishlist' else []), key='cat_' + collection)
        if cats:
            items = [x for x in items if x.get('category') in cats]
    if collection == 'guitars':
        filt = c3.selectbox('Stato setup', ['Tutti', 'Da fare', 'In scadenza', 'In regola', 'Data non indicata'], key='setup_filter')
        if filt != 'Tutti':
            items = [x for x in items if filt.casefold() in status(x).casefold()]
    if query:
        items = [x for x in items if query in ' '.join(str(x.get(k, '')) for k in ('brand', 'model', 'serialNumber', 'notes')).casefold()]
    order = st.selectbox('Ordina per', ['Marca / modello', 'Valore decrescente', 'Prezzo crescente', 'Priorità', 'Setup più vecchio'], key='order_' + collection)
    if order == 'Marca / modello':
        items = sorted(items, key=lambda x: title(x).casefold())
    elif order == 'Valore decrescente':
        items = sorted(items, key=lambda x: number(x.get('marketValue', x.get('budget'))), reverse=True)
    elif order == 'Prezzo crescente':
        items = sorted(items, key=lambda x: number(x.get('pricePaid', x.get('budget'))))
    elif order == 'Priorità':
        items = sorted(items, key=lambda x: {'Alta': 0, 'Media': 1, 'Bassa': 2}.get(x.get('priority'), 1))
    else:
        items = sorted(items, key=lambda x: x.get('lastSetup') or '')
    st.caption(f'{len(items)} elementi trovati. La vista compatta evita il caricamento delle foto.')
    compact = st.session_state.get('compact', False)
    limit = 12
    pages = max(1, math.ceil(len(items) / limit))
    page = st.number_input('Pagina', min_value=1, max_value=pages, value=1, key='page_' + collection + '_' + str(pages)) if pages > 1 else 1
    for item in items[(page - 1) * limit: page * limit]:
        with st.container(border=True):
            st.subheader(title(item))
            st.caption(str(item.get('type') if collection == 'gear' else item.get('category', '')) + ' · ' + str(item.get('year') or 'Anno non indicato'))
            if not compact:
                photo(item)
            if collection == 'wishlist':
                st.write(f"Budget: {euro(item.get('budget'))} · Priorità: {item.get('priority', 'Media')}")
                if item.get('notes'):
                    st.text(item['notes'])
                if st.button('✏️ Modifica desiderio', key='wish_edit_' + item['id']):
                    st.session_state.editor = {'collection': collection, 'id': item['id']}
                    st.rerun()
                with st.expander('🛒 Acquistato: inserisci i dati reali'):
                    purchase_form(item)
                with st.expander('🗑️ Sposta desiderio nel cestino'):
                    if confirmation('Conferma spostamento', 'wish_trash_' + item['id']) and mark_trash(collection, item):
                        st.rerun()
            else:
                st.write(f"Valore stimato: {euro(item.get('marketValue'))} · Costo totale: {euro(costs(item))}")
                if collection == 'guitars':
                    st.write(f"Setup: {status(item)} · {date_label(item.get('lastSetup'))}")
                    st.write(f"Corde: {status(item, 'lastStrings')} · {date_label(item.get('lastStrings'))}")
                if st.button('Apri scheda completa', key='open_' + item['id']):
                    st.session_state.detail_id = item['id']
                    st.rerun()
                if st.session_state.get('detail_id') == item['id']:
                    if st.button('Chiudi scheda', key='close_' + item['id']):
                        st.session_state.pop('detail_id', None)
                        st.rerun()
                    detail(collection, item)
    if items:
        st.download_button('Esporta elenco CSV', csv_bytes(items), file_name=collection + '.csv', mime='text/csv', key='csv_' + collection)


def statistics():
    db = st.session_state.db
    active = db['guitars'] + db['gear']
    a, b, c = st.columns(3)
    a.metric('Chitarre', len(db['guitars']))
    b.metric('Attrezzatura', len(db['gear']))
    c.metric('Valore complessivo stimato', euro(sum(number(x.get('marketValue')) for x in active)))
    a, b, c = st.columns(3)
    paid = sum(number(x.get('pricePaid')) for x in active)
    total = sum(costs(x) for x in active)
    a.metric('Spesa acquisti attivi', euro(paid))
    b.metric('Manutenzioni / modifiche', euro(total - paid))
    c.metric('Costo totale attivi', euro(total))
    st.caption('Valori manuali, non quotazioni verificate. Il risultato delle vendite non include imposte o commissioni non registrate.')
    rows = [{'Strumento': title(x), 'Tipo': x.get('type') or x.get('category'), 'Acquisto €': number(x.get('pricePaid')), 'Interventi €': costs(x) - number(x.get('pricePaid')), 'Costo totale €': costs(x), 'Stima attuale €': number(x.get('marketValue')), 'Stima meno costo €': number(x.get('marketValue')) - costs(x)} for x in active]
    if rows:
        st.markdown(html_table(['Strumento', 'Tipo', 'Acquisto', 'Interventi', 'Costo totale', 'Stima attuale', 'Stima meno costo'], [{'Strumento': r['Strumento'], 'Tipo': r['Tipo'], 'Acquisto': euro(r['Acquisto €']), 'Interventi': euro(r['Interventi €']), 'Costo totale': euro(r['Costo totale €']), 'Stima attuale': euro(r['Stima attuale €']), 'Stima meno costo': euro(r['Stima meno costo €'])} for r in rows]), unsafe_allow_html=True)
        brands = {}
        for item in active:
            brand = item.get('brand') or 'Non indicata'
            brands[brand] = brands.get(brand, 0) + number(item.get('marketValue'))
        st.subheader('Valore stimato per marca')
        st.markdown(bar_chart_html([{'Marca': k, 'Valore': v} for k, v in sorted(brands.items())], 'Marca', 'Valore', money=True), unsafe_allow_html=True)
        st.subheader('Distribuzione della collezione')
        categories = {}
        for item in active:
            cat = item.get('type') or item.get('category', 'Altro')
            categories[cat] = categories.get(cat, 0) + 1
        st.markdown(bar_chart_html([{'Categoria': k, 'Numero': v} for k, v in categories.items()], 'Categoria', 'Numero'), unsafe_allow_html=True)
        st.subheader('Storico del valore di uno strumento')
        chosen = st.selectbox('Strumento', [x['id'] for x in active], format_func=lambda v: title(next(x for x in active if x['id'] == v)), key='history_select')
        item = next(x for x in active if x['id'] == chosen)
        valid = [h for h in item.get('valueHistory', []) if parse_date(h.get('date'))]
        if valid:
            by_date = {}
            for h in valid:
                by_date[h['date']] = h['value']
            st.markdown(line_chart_html(sorted(by_date.items())), unsafe_allow_html=True)
        else:
            st.info('Non ci sono ancora valutazioni datate: registrale dalla scheda.')
    else:
        st.info('Aggiungi strumenti per vedere i grafici.')
    sold = db['sold']
    st.subheader('Risultato vendite')
    a, b, c = st.columns(3)
    a.metric('Strumenti venduti', len(sold))
    b.metric('Incassi', euro(sum(number(x.get('salePrice')) for x in sold)))
    c.metric('Incassi meno costi registrati', euro(sum(number(x.get('salePrice')) - costs(x) for x in sold)))


def comparison():
    pool = st.session_state.db['guitars'] + st.session_state.db['gear']
    st.caption('Confronto automatico locale basato su regole, non un modello IA e non una valutazione del suono o del mercato.')
    if len(pool) < 2:
        st.info('Servono almeno due strumenti o pezzi di attrezzatura.')
        return
    ids = [x['id'] for x in pool]
    find = lambda v: next(x for x in pool if x['id'] == v)
    a, b = st.columns(2)
    left = a.selectbox('Primo strumento', ids, format_func=lambda v: title(find(v)), key='compare_a')
    remaining = [i for i in ids if i != left]
    right = b.selectbox('Secondo strumento', remaining, format_func=lambda v: title(find(v)), key='compare_b')
    one, two = find(left), find(right)
    for col, item in [(a, one), (b, two)]:
        with col:
            st.subheader(title(item))
            if not st.session_state.get('compact'):
                photo(item)
            st.metric('Valore stimato', euro(item.get('marketValue')))
            st.metric('Costo totale', euro(costs(item)))
    fields = {**BASE_FIELDS, **GUITAR_FIELDS, **GEAR_FIELDS}
    st.markdown(html_table(['Campo', title(one)[:28] + ' (1)', title(two)[:28] + ' (2)'], [{'Campo': name, title(one)[:28] + ' (1)': str(one.get(k) or 'Non indicato'), title(two)[:28] + ' (2)': str(two.get(k) or 'Non indicato')} for k, name in fields.items() if one.get(k) or two.get(k)]), unsafe_allow_html=True)
    if st.button('🤖 Analizza confronto in locale'):
        conds = {'Nuovo': 100, 'Mint': 100, 'Ottimo': 88, 'Buono': 72, 'Usurato': 55, 'Relic / Usurato': 58, 'Da riparare': 25, 'Da restaurare': 25}
        scores = []
        for item in (one, two):
            names = list(GUITAR_FIELDS if item in st.session_state.db['guitars'] else GEAR_FIELDS)
            complete = sum(bool(item.get(k)) for k in names) / len(names) * 100
            cond = conds.get(item.get('condition'), 70)
            score = .65 * cond + .35 * complete
            scores.append(score)
            st.write(f'{title(item)}: {score:.0f}/100 · condizioni {cond}/100 · completezza {complete:.0f}%')
            if item in st.session_state.db['guitars']:
                st.write(f"Setup {status(item)}; corde {status(item, 'lastStrings')}.")
        st.info('Punteggio indicativo: 65% condizioni dichiarate, 35% completezza scheda. Prezzo alto non significa suono migliore; manutenzione sconosciuta non viene trasformata in una data inventata.')
        if abs(scores[0] - scores[1]) < 2:
            st.write('Schede sostanzialmente equivalenti secondo questi criteri.')
        else:
            st.write('Scheda con punteggio più alto: ' + title(one if scores[0] > scores[1] else two))


def archive():
    db = st.session_state.db
    st.subheader('💶 Strumenti venduti')
    if not db['sold']:
        st.info('Nessuna vendita registrata.')
    for item in db['sold']:
        with st.expander(title(item) + ' · ' + date_label(item.get('soldDate'))):
            st.write(f"Venduto a {euro(item.get('salePrice'))} · Costo totale {euro(costs(item))} · Risultato {euro(number(item.get('salePrice')) - costs(item))}")
            st.text('Acquirente: ' + str(item.get('buyer', '')) + '\n' + str(item.get('saleNotes', '')))
            if st.button('Prepara scheda venduto', key='sold_sheet_' + item['id']):
                st.session_state['sold_sheet_' + item['id']] = sheet_zip(item)
            if st.session_state.get('sold_sheet_' + item['id']):
                st.download_button('Scarica scheda', st.session_state['sold_sheet_' + item['id']], file_name='scheda_venduto.zip', key='sold_dl_' + item['id'])
            with st.expander('Annulla vendita / correggi registrazione'):
                if confirmation('Conferma ritorno in collezione', 'unsell_' + item['id']):
                    candidate = copy.deepcopy(db)
                    candidate['sold'] = [x for x in candidate['sold'] if x['id'] != item['id']]
                    restored = copy.deepcopy(item)
                    source = restored.pop('sourceCollection', 'guitars')
                    for f in ('salePrice', 'soldDate', 'saleNotes', 'buyer'):
                        restored.pop(f, None)
                    candidate[source if source in COLLECTIONS else 'guitars'].append(restored)
                    if commit(candidate, 'prima_annulla_vendita', protect=True):
                        st.rerun()
    st.subheader('🗑️ Cestino recuperabile')
    st.caption('Lo spostamento nel cestino non cancella le foto. L’eliminazione definitiva richiede due conferme e crea un backup.')
    if not db['trash']:
        st.info('Il cestino è vuoto.')
    for record in db['trash']:
        item = record['item']
        with st.expander(title(item) + ' · eliminato il ' + date_label(record.get('deletedAt'))):
            if st.button('♻️ Recupera elemento', key='recover_' + record['id']):
                candidate = copy.deepcopy(db)
                candidate['trash'] = [x for x in candidate['trash'] if x['id'] != record['id']]
                source = record.get('collection')
                candidate[source if source in COLLECTIONS else 'guitars'].append(copy.deepcopy(item))
                if commit(candidate):
                    st.rerun()
            if confirmation('Elimina definitivamente dal cestino', 'purge_' + record['id']):
                candidate = copy.deepcopy(db)
                candidate['trash'] = [x for x in candidate['trash'] if x['id'] != record['id']]
                # Le foto sono conservate per non danneggiare riferimenti condivisi/backup.
                if commit(candidate, 'prima_eliminazione_definitiva', protect=True):
                    st.rerun()


def settings_page():
    db = st.session_state.db
    settings = db.get('settings', {})
    st.subheader('🖼️ Sfondo personalizzato')
    st.caption('La tua foto viene mostrata come sfondo reale. Nessuna immagine predefinita viene caricata senza la tua scelta.')
    with st.form('background_form'):
        upload = st.file_uploader('Carica una foto di sfondo', type=['jpg', 'jpeg', 'png', 'webp'])
        visible = st.checkbox('Mostra la foto di sfondo', value=bool(settings.get('backgroundEnabled', False)))
        opacity = st.slider('Visibilità dello sfondo', min_value=5, max_value=60, value=max(5, min(60, int(number(settings.get('backgroundOpacity'), 15)))))
        if st.form_submit_button('Salva sfondo e visibilità'):
            candidate = copy.deepcopy(db)
            created = None
            try:
                if upload:
                    p = save_photo(upload, 'background')
                    created = ROOT / p
                    candidate['settings']['background'] = p
                candidate['settings'].update({'backgroundEnabled': visible, 'backgroundOpacity': opacity})
                if commit(candidate):
                    st.rerun()
                if created:
                    created.unlink(missing_ok=True)
            except Exception:
                if created:
                    created.unlink(missing_ok=True)
                st.error('Foto di sfondo non valida. Prova un JPG/PNG più piccolo.')
    if st.button('🎨 Tema base senza foto'):
        candidate = copy.deepcopy(db)
        candidate['settings']['backgroundEnabled'] = False
        if commit(candidate):
            st.rerun()
    st.subheader('📥 Backup su richiesta')
    st.caption('Il backup viene preparato solo quando premi il pulsante; include dati, foto, venduti, cestino e sfondo. I backup automatici conservano gli ultimi 20 archivi nella cartella vault_backups.')
    if st.button('Prepara backup ZIP'):
        try:
            st.session_state.prepared_backup = backup_bytes(db)
        except Exception:
            st.error('Non è stato possibile preparare il backup: verifica che le foto siano leggibili.')
    if st.session_state.get('prepared_backup'):
        st.download_button('Scarica backup ZIP', st.session_state.prepared_backup, file_name=f'vault_backup_{today()}.zip', mime='application/zip')
    st.subheader('📤 Ripristino protetto')
    up = st.file_uploader('Seleziona backup ZIP', type=['zip'], key='restore_upload')
    if up:
        try:
            payload, photos = inspect_backup(up.getvalue())
            st.write(f"Contenuto: {len(payload['guitars'])} chitarre · {len(payload['gear'])} attrezzature · {len(payload['wishlist'])} desideri · {len(photos)} foto")
            st.warning('Il ripristino sostituisce la collezione corrente. Prima viene salvato un backup completo dello stato precedente.')
            if confirmation('Conferma sostituzione e ripristino', 'restore_' + hashlib.sha256(up.getvalue()).hexdigest()[:12]):
                if restore_backup(up.getvalue()):
                    st.session_state.pop('editor', None)
                    st.session_state.pop('detail_id', None)
                    st.rerun()
        except Exception:
            st.error('Archivio non leggibile o non compatibile. Nessuna modifica eseguita.')
    if BACKUP_DIR.exists():
        choices = sorted([p for p in BACKUP_DIR.iterdir() if p.suffix == '.zip'], reverse=True)
        if choices:
            st.subheader('Backup automatici disponibili')
            selected = st.selectbox('Scegli un archivio', choices, format_func=lambda p: p.name)
            if st.button('Prepara download backup automatico'):
                st.session_state.auto_backup = (selected.name, selected.read_bytes())
            if st.session_state.get('auto_backup'):
                name, data = st.session_state.auto_backup
                st.download_button('Scarica backup automatico', data, file_name=name, mime='application/zip')
    st.subheader('Compatibilità e privacy')
    st.write('L’app gestisce la collezione in locale. Non carica font Google, non invia i dati della collezione a servizi IA e non richiede chiavi API. Per chiudere schede e grafici non necessari usa il menu laterale e la vista compatta.')


def apply_theme():
    st.markdown('''<style>
.stApp{background:#111315;color:#e8e8e8;font-family:Arial,sans-serif}
[data-testid="stHeader"]{background:#111315!important;color:#eee!important}
[data-testid="stWidgetLabel"] p,.stApp label,.stApp label p,[data-testid="stMetricLabel"] p{color:#dedede!important}
[data-testid="stMarkdownContainer"] p{color:#dedede}
.stButton button,.stDownloadButton button,[data-testid="stFileUploader"] button{background:#292d32!important;color:#eee!important;border:1px solid #666!important}
.stButton button p,.stDownloadButton button p,[data-testid="stFileUploader"] button p,[data-testid="stFormSubmitButton"] button p{color:#eee!important}
[data-testid="stFormSubmitButton"] button{background:#292d32!important;color:#eee!important;border:1px solid #666!important}
[data-testid="stFormSubmitButton"] button p{font-weight:600}
.stButton button[kind="primary"],button[kind="primaryFormSubmit"]{background:#9b7738!important}
button:disabled{opacity:.45}
.stApp input,.stApp textarea,[data-baseweb="select"]>div{background:#25282c!important;color:#eee!important}
.stApp input::placeholder,.stApp textarea::placeholder{color:#aaa!important;opacity:1}
[data-baseweb="select"] span{color:#ddd!important}
[data-baseweb="select"]>div>div{color:#ddd!important}
[data-testid="stAlertContainer"]{background:#20282c!important;color:#eee!important}
[data-testid="stAlertContainer"] p{color:#eee!important}
[data-testid="stSidebar"]{background:#1b1e21;color:#eee}
h1,h2,h3{font-family:Georgia,serif;color:#d5b77b}
[data-testid="stMetricValue"]{color:#d5b77b}
[data-testid="stVerticalBlockBorderWrapper"]{background:rgba(25,28,31,.88);border-radius:8px}
[class*="st-key-photo_"]{position:relative;overflow:hidden;border-radius:8px;max-width:450px;--lx:50%;--ly:50%}
[class*="st-key-photo_"] [data-testid="stVerticalBlock"]{gap:0}
[class*="st-key-photo_"] [data-testid="stImage"]{width:100%}
[class*="st-key-photo_"] img{display:block;width:100%;height:auto}
[class*="st-key-lenscopy_"]{position:absolute!important;inset:0!important;width:100%!important;pointer-events:none;opacity:0;z-index:3}
[class*="st-key-lenscopy_"] img{clip-path:circle(35px at var(--lx) var(--ly));transform:scale(2);transform-origin:var(--lx) var(--ly);filter:drop-shadow(0 0 2px #d5b77b)}
[class*="st-key-photo_"]:has(.lens-grid:hover) [class*="st-key-lenscopy_"]{opacity:1}
[class*="st-key-photo_"] [data-testid="stElementContainer"]:has(.lens-grid){position:absolute;inset:0;z-index:4;height:100%}
.lens-grid{position:absolute;inset:0;display:grid;grid-template-columns:repeat(10,1fr);grid-template-rows:repeat(10,1fr);cursor:crosshair;width:100%;height:100%}
.lens-grid span{display:block;width:100%;height:100%}
.st-key-vault_background{position:fixed!important;inset:0!important;z-index:0!important;pointer-events:none!important;width:100vw!important;height:100vh!important;overflow:hidden!important}
.st-key-vault_background [data-testid="stImage"]{width:100vw!important;height:100vh!important}
.st-key-vault_background img{width:100vw!important;height:100vh!important;object-fit:cover!important}
[data-testid="stMainBlockContainer"]{position:relative;z-index:1}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>''', unsafe_allow_html=True)
    lens_rules = ''.join(f'[class*="st-key-photo_"]:has(.lens-p{r}-{c}:hover){{--lx:{5+c*10}%;--ly:{5+r*10}%}}' for r in range(10) for c in range(10))
    st.markdown('<style>' + lens_rules + '</style>', unsafe_allow_html=True)
    settings = st.session_state.db.get('settings', {})
    bg = resolve_image(settings.get('background'))
    if settings.get('backgroundEnabled') and bg:
        opacity = max(.05, min(.6, number(settings.get('backgroundOpacity'), 15) / 100))
        st.markdown(f'<style>.st-key-vault_background{{opacity:{opacity:.2f}}}</style>', unsafe_allow_html=True)
        with st.container(key='vault_background'):
            st.image(str(bg), use_container_width=True)


def main():
    st.set_page_config(page_title='Guitar Rack & Vault Pro', page_icon='🎸', layout='wide')
    if 'db' not in st.session_state:
        try:
            st.session_state.db = load_db()
            st.session_state.disk_revision = revision()
        except Exception:
            st.error('Il database non è leggibile. L’app si è fermata per proteggere i tuoi dati: non sono stati caricati esempi e il file originale non è stato sostituito.')
            st.info('Conserva una copia di vault_data.json. Puoi recuperare un backup automatico dalla cartella vault_backups oppure caricare qui un backup valido.')
            recovery = st.file_uploader('Backup ZIP da recuperare', type=['zip'], key='emergency_recovery')
            if recovery:
                try:
                    inspect_backup(recovery.getvalue())
                    if confirmation('Conferma recupero dal backup', 'emergency'):
                        st.session_state.disk_revision = revision()
                        if restore_backup(recovery.getvalue()):
                            st.rerun()
                except Exception:
                    st.error('Backup non valido. Il file originale non è stato toccato.')
            st.stop()
    apply_theme()
    if st.session_state.get('flash'):
        st.success(st.session_state.pop('flash'))
    with st.sidebar:
        st.header('🎸 Guitar Vault')
        section = st.radio('Vai a', ['Rack & Manutenzione', 'Galleria', 'Attrezzatura', 'Wishlist', 'Confronto', 'Statistiche', 'Venduti & Cestino', 'Impostazioni & Backup'], key='nav')
        st.checkbox('Vista compatta senza foto', key='compact')
        active = st.session_state.db['guitars'] + st.session_state.db['gear']
        st.metric('Valore totale stimato', euro(sum(number(x.get('marketValue')) for x in active)))
        st.caption(f"{len(st.session_state.db['guitars'])} chitarre · {len(st.session_state.db['gear'])} attrezzature")
        st.caption('Solo la sezione selezionata viene caricata.')
    st.title('🎸 Guitar Rack & Vault Pro')
    st.header(section)
    if section == 'Rack & Manutenzione':
        inventory('guitars')
    elif section == 'Attrezzatura':
        inventory('gear')
    elif section == 'Wishlist':
        inventory('wishlist')
    elif section == 'Galleria':
        pool = st.session_state.db['guitars'] + st.session_state.db['gear']
        cats = st.multiselect('Categorie / tipi', CATEGORIES + TYPES, key='gallery_cats')
        if cats:
            pool = [x for x in pool if (x.get('type') or x.get('category')) in cats]
        pages = max(1, math.ceil(len(pool) / 12))
        page = st.number_input('Pagina galleria', 1, pages, 1, key='gallery_page_' + str(pages))
        if not pool:
            st.info('La galleria è vuota.')
        cols = st.columns(3)
        for i, item in enumerate(pool[(page-1)*12:page*12]):
            with cols[i % 3]:
                st.subheader(title(item))
                if not st.session_state.get('compact'):
                    photo(item)
                st.caption(euro(item.get('marketValue')))
    elif section == 'Statistiche':
        statistics()
    elif section == 'Confronto':
        comparison()
    elif section == 'Venduti & Cestino':
        archive()
    else:
        settings_page()


if __name__ == '__main__':
    main()
