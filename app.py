from flask import Flask, render_template, session, redirect, url_for, request, jsonify
import json, os, requests
import threading
from datetime import datetime
from functools import wraps
from werkzeug.utils import secure_filename
import pymongo
import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
app.secret_key = 'geetha_gold_secret_2026'

UPLOAD_FOLDER = "static/images/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

# ── MongoDB Setup ───────────────────────────────────
MONGO_URI = os.environ.get('MONGO_URI', "mongodb://localhost:27017/")
try:
    client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    client.server_info() # trigger connection to verify
    db = client['geetha_gold']
    print("Connected to MongoDB successfully!")
except Exception as e:
    print(f"Could not connect to MongoDB, falling back to local JSON only: {e}")
    db = None

# ── helpers ─────────────────────────────────────────

file_lock = threading.Lock()

from typing import Any
def load_json(filename: str) -> Any:
    collection_name = filename.split('.')[0] # 'rates', 'products', 'users'
    
    # Try MongoDB first
    if db is not None:
        collection = db[collection_name]
        data = collection.find_one({'_id': 'data'})
        if data and 'content' in data:
            return data['content']
            
    # Fallback to local files (and auto-migrate to Mongo if Mongo is connected but empty)
    path = os.path.join(DATA_DIR, filename)
    with file_lock:
        try:
            with open(path) as f:
                local_data = json.load(f)
                
                # Auto-initialize Mongo with local JSON data!
                if db is not None:
                    db[collection_name].update_one({'_id': 'data'}, {'$set': {'content': local_data}}, upsert=True)
                    
                return local_data
        except Exception:
            return [] if filename in ('products.json', 'users.json') else {}


def save_json(filename, data):
    collection_name = filename.split('.')[0]
    
    # Save to MongoDB
    if db is not None:
        db[collection_name].update_one({'_id': 'data'}, {'$set': {'content': data}}, upsert=True)
        
    # Also attempt to save locally (will fail gracefully on Vercel)
    path = os.path.join(DATA_DIR, filename)
    with file_lock:
        try:
            with open(path, 'w') as f:
                json.dump(data, f, indent=2)
        except (OSError, IOError) as e:
            print(f"Warning: Could not write to {path} locally. Expected on Vercel: {e}")

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ── pages ─────────────────────────────────────────

@app.route('/')
def index():
    products = load_json('products.json')
    import random
    featured = random.sample(products, min(3, len(products))) if products else []
    return render_template('index.html', featured=featured)

@app.route('/live')
def live():
    return render_template('live.html')

@app.route('/products')
def products():
    products = load_json('products.json')
    return render_template('products.html', products=products)

@app.route('/tools')
def tools():
    return render_template('tools.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/pledge')
def pledge():
    return render_template('pledge.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        users = load_json('users.json')
        username = request.form.get('username')
        password = request.form.get('password')
        for u in users:
            if u['username'] == username and u['password'] == password:
                session['user'] = username
                session['role'] = u['role']
                if u['role'] == 'admin':
                    return redirect(url_for('admin'))
                return redirect(url_for('index'))
        error = 'Invalid credentials. Please try again.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/admin')
@admin_required
def admin():
    products = load_json('products.json')
    rates = load_json('rates.json')
    return render_template('admin.html', products=products, rates=rates)

# ───────────────────────────────────────────────────
# FIXED API SECTION (NO KEY, 100% WORKING)
# ───────────────────────────────────────────────────

import logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger('geetha_gold')

# USD → INR (NO KEY)
def _fetch_usd_inr(fallback_val, fallback_prev=None):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        url = "https://query1.finance.yahoo.com/v8/finance/chart/INR=X"
        r = requests.get(url, headers=headers, timeout=10)

        log.info(f'[USD/INR] status={r.status_code}')

        if r.status_code == 200:
            meta = r.json()['chart']['result'][0]['meta']
            inr = meta['regularMarketPrice']
            prev_inr = meta.get('chartPreviousClose', fallback_prev or inr)
            if inr:
                log.info(f'[USD/INR] live = {inr} prev = {prev_inr}')
                return float(inr), float(prev_inr)

    except Exception as e:
        log.error(f'[USD/INR] exception: {e}')

    log.warning(f'[USD/INR] fallback = {fallback_val}')
    return float(fallback_val), float(fallback_prev if fallback_prev else fallback_val)


# GOLD + SILVER (NO KEY)
def _fetch_metals(fallback_gold, fallback_silver, prev_gold=None, prev_silver=None):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        
        # Fetch Gold (GC=F)
        r_gold = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/GC=F", headers=headers, timeout=2)
        meta_g = r_gold.json()['chart']['result'][0]['meta']
        gold_usd = float(meta_g['regularMarketPrice'])
        prev_gold_usd = float(meta_g.get('chartPreviousClose', prev_gold or gold_usd))

        # Fetch Silver (SI=F)
        r_silver = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/SI=F", headers=headers, timeout=2)
        meta_s = r_silver.json()['chart']['result'][0]['meta']
        silver_usd = float(meta_s['regularMarketPrice'])
        prev_silver_usd = float(meta_s.get('chartPreviousClose', prev_silver or silver_usd))

        log.info(f'[METALS] gold={gold_usd} silver={silver_usd} prev_gold={prev_gold_usd} prev_silver={prev_silver_usd}')
        return gold_usd, silver_usd, prev_gold_usd, prev_silver_usd, True

    except Exception as e:
        log.error(f'[METALS] exception: {e}')
        return None, None, None, None, False


# ── MAIN API ───────────────────────────────────────
import time

API_CACHE = {
    'last_fetch': 0,
    'usd_inr': None,
    'gold_usd': None,
    'silver_usd': None,
    'ok': False
}
fetch_lock = threading.Lock()

@app.route('/api/rates')
def api_rates():
    global API_CACHE
    now = time.time()

    # 1. Update cache if older than 3 seconds
    if now - API_CACHE['last_fetch'] > 3.0:
        with fetch_lock:
            if time.time() - API_CACHE['last_fetch'] > 3.0:
                fallback = load_json('rates.json')
                if not isinstance(fallback, dict):
                    fallback = {}
                prev_usd = fallback.get('usd_inr_prev', fallback.get('usd_inr', 85.0))
                usd_inr, prev_usd_inr = _fetch_usd_inr(fallback.get('usd_inr', 85.0), prev_usd)
                
                gold_usd, silver_usd, prev_gold_usd, prev_silver_usd, ok = _fetch_metals(
                    fallback.get('gold_999_per_gram', 7500),
                    fallback.get('silver_per_gram', 95),
                    fallback.get('gold_yesterday_999', 7500),
                    fallback.get('silver_yesterday', 95)
                )
                API_CACHE['usd_inr'] = usd_inr
                API_CACHE['gold_usd'] = gold_usd
                API_CACHE['silver_usd'] = silver_usd
                API_CACHE['ok'] = ok
                API_CACHE['last_fetch'] = time.time()
                
                # Save purely to fallback DB ONLY when fetching fresh API data
                if ok:
                    INDIA_PREMIUM = 1.0617 
                    base_gold_999 = gold_usd * usd_inr / 31.1035
                    base_silver = silver_usd * usd_inr / 31.1035
                    
                    prev_base_gold = prev_gold_usd * prev_usd_inr / 31.1035
                    prev_base_silver = prev_silver_usd * prev_usd_inr / 31.1035
                    yest_g999 = round(prev_base_gold * INDIA_PREMIUM, 2)
                    yest_g916 = round(prev_base_gold * INDIA_PREMIUM * 0.916, 2)
                    yest_s = round(prev_base_silver * INDIA_PREMIUM, 2)

                    live_data = {
                        'gold_999_per_gram': round(base_gold_999 * INDIA_PREMIUM, 2),
                        'gold_916_per_gram': round(base_gold_999 * INDIA_PREMIUM * 0.916, 2),
                        'silver_per_gram': round(base_silver * INDIA_PREMIUM, 2),
                        'usd_inr': usd_inr,
                        'usd_inr_prev': prev_usd_inr,
                        'gold_yesterday_999': yest_g999,
                        'gold_yesterday_916': yest_g916,
                        'silver_yesterday': yest_s,
                        'timestamp': datetime.now().isoformat()
                    }
                    fallback.update(live_data)
                    save_json('rates.json', fallback)
                
                API_CACHE['fallback_cache'] = dict(fallback)

    # 2. Return instantly from RAM Cache if available (ultra-fast)
    if API_CACHE['ok']:
        base_gold_999 = API_CACHE['gold_usd'] * API_CACHE['usd_inr'] / 31.1035
        base_silver = API_CACHE['silver_usd'] * API_CACHE['usd_inr'] / 31.1035
        INDIA_PREMIUM = 1.0617 
        
        live_data = dict(API_CACHE.get('fallback_cache', {}))
        live_data.update({
            'gold_999_per_gram': round(base_gold_999 * INDIA_PREMIUM, 2),
            'gold_916_per_gram': round(base_gold_999 * INDIA_PREMIUM * 0.916, 2),
            'silver_per_gram': round(base_silver * INDIA_PREMIUM, 2),
            'usd_inr': API_CACHE['usd_inr'],
            'timestamp': datetime.now().isoformat(),
            'source': 'live'
        })
        return jsonify(live_data)

    # 3. Total Fallback (if Yahoo is blocked entirely)
    raw_fallback = load_json('rates.json')
    fallback: dict = raw_fallback if isinstance(raw_fallback, dict) else {}
    fallback['source'] = 'fallback'

    fallback['timestamp'] = fallback.get('timestamp', datetime.now().isoformat())
    fallback['usd_inr'] = API_CACHE['usd_inr'] or fallback.get('usd_inr', 85.0)
    return jsonify(fallback)


@app.route('/api/futures')
def api_futures():
    # Frontend falls back mathematically if fields are absent
    return jsonify({})


@app.route('/api/currency')
def api_currency():
    global API_CACHE
    now = time.time()
    
    if now - API_CACHE['last_fetch'] > 3.0:
        with fetch_lock:
            if time.time() - API_CACHE['last_fetch'] > 3.0:
                fallback = load_json('rates.json')
                if not isinstance(fallback, dict):
                    fallback = {}
                usd_inr = _fetch_usd_inr(fallback.get('usd_inr', 85.0))
                API_CACHE['usd_inr'] = usd_inr
                API_CACHE['last_fetch'] = time.time()
                
                if fallback.get('usd_inr') != usd_inr:
                    fallback['usd_inr'] = usd_inr
                    save_json('rates.json', fallback)

    usd_inr = API_CACHE['usd_inr'] or 85.0
    return jsonify({'usd_inr': usd_inr})


# ── ADMIN UPDATE ───────────────────────────────────

@app.route('/api/update', methods=['POST'])
@admin_required
def api_update():
    data = request.json
    raw_rates = load_json('rates.json')
    rates: dict = raw_rates if isinstance(raw_rates, dict) else {}
    rates.update(data)
    save_json('rates.json', rates)
    return jsonify({'status': 'ok'})


# ── PRODUCT CRUD (UNCHANGED) ───────────────────────

@app.route('/admin/product/add', methods=['POST'])
@admin_required
def add_product():
    name = request.form['name']
    weight = request.form['weight']
    purity = request.form['purity']
    category = request.form['category']

    image_url = request.form.get('image')
    image_file = request.files.get('image_file')

    if image_file and image_file.filename != '':
        filename = secure_filename(image_file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image_file.save(filepath)
        image_path = '/' + filepath.replace("\\", "/")
    else:
        image_path = image_url if image_url else ""

    products = load_json('products.json')
    new_id = max([p['id'] for p in products], default=0) + 1

    products.append({
        "id": new_id,
        "name": name,
        "weight": weight,
        "purity": purity,
        "category": category,
        "image": image_path
    })

    save_json('products.json', products)
    return redirect('/admin')


@app.route('/admin/product/delete/<int:id>')
@admin_required
def delete_product(id):
    products = load_json('products.json')
    products = [p for p in products if p['id'] != id]
    save_json('products.json', products)
    return redirect('/admin')


# ── RUN ────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True, port=8080)