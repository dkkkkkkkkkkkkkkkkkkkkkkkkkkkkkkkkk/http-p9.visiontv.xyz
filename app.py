from flask import Flask, request, jsonify, render_template_string, redirect, url_for
import re
import random
import string
import json
import os
from datetime import datetime, timedelta

app = Flask(__name__)

# === VERİ KALICILIĞI ===
DB_FILE = "xtream_database.json"

def load_data():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {"channels": [], "users": []}

def save_data(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

DATA_STORE = load_data()

# === ADMIN KREDİSYALLARI ===
ADMIN_USER = "admin"
ADMIN_PASS = "ekber20132014"

# === RANDOM ÜRETİCİLER ===
def random_string(length=8):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def random_date(min_days=30, max_days=62):
    days = random.randint(min_days, max_days)
    return (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')

# === BASİT AUTH DEKORATÖRÜ ===
from functools import wraps

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or auth.username != ADMIN_USER or auth.password != ADMIN_PASS:
            return app.response_class(
                response="Unauthorized",
                status=401,
                headers={"WWW-Authenticate": 'Basic realm="Xtream Panel Login"'}
            )
        return f(*args, **kwargs)
    return decorated

# === M3U AYRIŞTIRMA FONKSİYONU ===
def parse_m3u_content(content):
    """
    M3U içeriğini ayrıştırır.
    Her kanal için: id, name, url, genre (kategori), logo
    """
    channels = []
    counter = 1
    current_name = ""
    current_logo = ""
    current_genre = "Genel"

    for line in content.split('\n'):
        line = line.strip()

        # EXTINF satırı - metadata burada
        if line.startswith('#EXTINF:'):
            # tvg-logo="..." yakala
            logo_match = re.search(r'tvg-logo=["\'](.*?)["\']', line)
            current_logo = logo_match.group(1) if logo_match else ""

            # group-title="..." yakala (KATEGORİ)
            group_match = re.search(r'group-title=["\'](.*?)["\']', line)
            current_genre = group_match.group(1) if group_match else "Genel"

            # Kanal adını al (virgülden sonrası)
            if ',' in line:
                current_name = line.split(',', 1)[1].strip()

        # URL satırı
        elif line.startswith('http://') or line.startswith('https://'):
            if current_name:
                channels.append({
                    "id": str(counter),
                    "name": current_name,
                    "url": line,
                    "genre": current_genre,
                    "logo": current_logo
                })
                counter += 1
                # Reset
                current_name = ""
                current_logo = ""
                current_genre = "Genel"

    return channels

# === ADMIN PANEL ŞABLONU ===
ADMIN_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Xtream M3U Panel</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: #0b0f19;
            color: #f8fafc;
            font-family: 'Segoe UI', Tahoma, sans-serif;
            padding: 25px;
        }
        .container { max-width: 1300px; margin: 0 auto; }

        header {
            border-bottom: 1px solid #22314d;
            padding-bottom: 18px;
            margin-bottom: 25px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
        }
        header h1 { font-size: 1.6rem; letter-spacing: 1px; }
        header h1 span { color: #2563eb; }
        header .stats { color: #94a3b8; font-size: 0.9rem; }

        .grid-2 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 25px;
        }

        .box {
            background: #131a2c;
            border: 1px solid #22314d;
            border-radius: 12px;
            padding: 22px;
            margin-bottom: 20px;
        }

        .box h2 {
            font-size: 1.1rem;
            color: #fff;
            border-bottom: 1px solid #22314d;
            padding-bottom: 10px;
            margin-bottom: 15px;
        }

        input, textarea, button, select {
            width: 100%;
            padding: 12px 14px;
            background: #090d16;
            border: 1px solid #22314d;
            color: #fff;
            border-radius: 8px;
            font-size: 14px;
            outline: none;
        }
        input:focus, textarea:focus { border-color: #2563eb; }
        button {
            background: #2563eb;
            border: none;
            font-weight: 600;
            cursor: pointer;
            margin-top: 6px;
        }
        button:hover { background: #1d4ed8; }
        .btn-green { background: #10b981; }
        .btn-green:hover { background: #059669; }
        .btn-purple { background: #7c3aed; }
        .btn-purple:hover { background: #6d28d9; }
        .btn-red { background: #ef4444; }
        .btn-red:hover { background: #dc2626; }
        .btn-outline {
            background: transparent;
            border: 1px solid #2563eb;
            color: #2563eb;
        }

        .flex-row {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            margin-bottom: 10px;
        }
        .flex-row input, .flex-row button { margin-top: 0; }
        .flex-row input { flex: 1; min-width: 120px; }
        .flex-row button { flex: 0 0 auto; padding: 12px 20px; }

        .table-wrapper {
            max-height: 400px;
            overflow-y: auto;
            border: 1px solid #22314d;
            border-radius: 8px;
            margin-top: 10px;
        }
        table { width: 100%; border-collapse: collapse; }
        th, td {
            padding: 10px 12px;
            font-size: 0.85rem;
            border-bottom: 1px solid #1a2744;
            text-align: left;
        }
        th {
            background: #0c1220;
            color: #94a3b8;
            position: sticky;
            top: 0;
        }
        tr:hover td { background: #0f1729; }
        .badge-aktif { color: #10b981; font-weight: bold; }
        .badge-pasif { color: #ef4444; font-weight: bold; }

        .info-box {
            background: #0c1220;
            border: 1px solid #22314d;
            border-radius: 8px;
            padding: 15px 20px;
            margin-bottom: 20px;
            font-size: 0.9rem;
        }
        .info-box strong { color: #2563eb; }

        .url-display {
            background: #090d16;
            border: 1px solid #2563eb;
            border-radius: 8px;
            padding: 14px;
            font-family: monospace;
            font-size: 13px;
            color: #60a5fa;
            word-break: break-all;
            cursor: pointer;
            margin-top: 8px;
        }
        .url-display:hover { background: #0f1729; }

        .channel-logo { width: 30px; height: 30px; object-fit: contain; border-radius: 4px; background: #000; }
        .msg { padding: 10px 14px; border-radius: 6px; margin-bottom: 12px; font-size: 0.9rem; }
        .msg-success { background: #064e3b; border: 1px solid #10b981; color: #6ee7b7; }
        .msg-error { background: #450a0a; border: 1px solid #ef4444; color: #fca5a5; }

        .file-input-wrapper {
            position: relative;
            margin-bottom: 15px;
        }
        .file-input-wrapper input[type="file"] {
            padding: 25px 20px;
            border: 1px dashed #2563eb;
            background: #090d16;
            cursor: pointer;
            text-align: center;
        }
        .file-input-wrapper input[type="file"]::file-selector-button {
            background: #2563eb;
            color: #fff;
            border: none;
            padding: 8px 18px;
            border-radius: 6px;
            cursor: pointer;
            margin-right: 15px;
            font-weight: 600;
        }
        .file-input-wrapper input[type="file"]::file-selector-button:hover {
            background: #1d4ed8;
        }

        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #0c1220; }
        ::-webkit-scrollbar-thumb { background: #22314d; border-radius: 4px; }

        .genre-badge {
            display: inline-block;
            background: #1a2744;
            color: #94a3b8;
            padding: 2px 10px;
            border-radius: 12px;
            font-size: 0.8rem;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>Xtream <span>//</span> M3U Panel</h1>
                <div class="stats" style="margin-top: 4px;">
                    Kanal: {{ channels|length }} &nbsp;|&nbsp; Kullanıcı: {{ users|length }}
                    &nbsp;|&nbsp; Kategori: {{ genre_count }}
                </div>
            </div>
            <div style="font-size: 0.85rem; color: #94a3b8;">
                {{ host }}
            </div>
        </header>

        <div class="info-box">
            <div><strong>M3U Link:</strong> http://{{ host }}/get.php?username=KULLANICI&password=SIFRE&type=m3u_plus</div>
            <div style="margin-top: 6px; color: #94a3b8; font-size: 0.85rem;">
                Bu linki TiviMate, IPTV Smarters, VLC, OTT Navigator ile kullan.
            </div>
        </div>

        {% if msg %}
        <div class="msg msg-success">{{ msg }}</div>
        {% endif %}
        {% if err %}
        <div class="msg msg-error">{{ err }}</div>
        {% endif %}

        <div class="grid-2">
            <!-- M3U DOSYASI YÜKLE (KENDİ DOSYAN) -->
            <div class="box" style="border-color: #10b981;">
                <h2>📂 Kendi M3U Dosyanı Yükle</h2>
                <form action="/admin/upload-m3u" method="POST" enctype="multipart/form-data">
                    <div class="file-input-wrapper">
                        <input type="file" name="m3u_file" accept=".m3u,.txt,.m3u8" required>
                    </div>
                    <button type="submit" class="btn-green">KANALLARI AYRIŞTIR &amp; YÜKLE</button>
                </form>
                <div style="margin-top: 10px; color: #64748b; font-size: 0.8rem;">
                    Kanal adı, logosu, linki ve kategorisi (group-title) otomatik ayrıştırılır.
                </div>
            </div>

            <!-- KULLANICI ÜRET -->
            <div class="box">
                <h2>Random Kullanıcı Üret</h2>
                <form action="/admin/generate-users" method="POST">
                    <div class="flex-row">
                        <input type="number" name="count" value="5" min="1" max="100" placeholder="Adet" style="flex: 0 0 80px;">
                        <button type="submit" class="btn-purple" style="flex: 1;">RANDOM KULLANICI ÜRET</button>
                    </div>
                </form>
                <div style="margin-top: 8px; color: #64748b; font-size: 0.8rem;">
                    Random kullanıcı adı + şifre + 1-2 ay arası vade.
                </div>
            </div>
        </div>

        <div class="grid-2">
            <!-- KULLANICI YÖNETİMİ -->
            <div class="box">
                <h2>Manuel Kullanıcı Ekle</h2>
                <form action="/admin/add-user" method="POST">
                    <div class="flex-row">
                        <input type="text" name="username" placeholder="Kullanıcı" required>
                        <input type="text" name="password" placeholder="Şifre" required>
                        <input type="date" name="expiry" required>
                        <button type="submit">EKLE</button>
                    </div>
                </form>

                <h2 style="margin-top: 20px;">Kullanıcılar ({{ users|length }})</h2>
                <div class="table-wrapper">
                    <table>
                        <thead><tr><th>Kullanıcı</th><th>Şifre</th><th>Vade</th><th>Durum</th><th>İşlem</th></tr></thead>
                        <tbody>
                            {% for u in users %}
                            <tr>
                                <td style="color: #60a5fa;">{{ u.username }}</td>
                                <td style="color: #94a3b8;">{{ u.password }}</td>
                                <td>{{ u.expiry }}</td>
                                <td>{% if u.is_active %}<span class="badge-aktif">Aktif</span>{% else %}<span class="badge-pasif">Pasif</span>{% endif %}</td>
                                <td>
                                    <a href="/admin/toggle-user/{{ u.username }}" style="color: #7c3aed; text-decoration: none; font-size: 0.85rem;">
                                        {% if u.is_active %}Pasif Yap{% else %}Aktif Yap{% endif %}
                                    </a>
                                    &nbsp;|&nbsp;
                                    <a href="/admin/delete-user/{{ u.username }}" style="color: #ef4444; text-decoration: none; font-size: 0.85rem;" onclick="return confirm('Emin misin?')">Sil</a>
                                </td>
                            </tr>
                            {% endfor %}
                            {% if not users %}
                            <tr><td colspan="5" style="text-align: center; color: #64748b; padding: 20px;">Henüz kullanıcı yok</td></tr>
                            {% endif %}
                        </tbody>
                    </table>
                </div>
            </div>

            <!-- KANALLAR -->
            <div class="box">
                <h2>Kanallar ({{ channels[:100]|length }} / {{ channels|length }})</h2>
                {% if channels %}
                <div class="table-wrapper">
                    <table>
                        <thead><tr><th>#</th><th></th><th>Kanal</th><th>Kategori</th></tr></thead>
                        <tbody>
                            {% for c in channels[:100] %}
                            <tr>
                                <td style="color: #64748b;">{{ c.id }}</td>
                                <td><img class="channel-logo" src="{{ c.logo }}" onerror="this.style.display='none'"></td>
                                <td>{{ c.name }}</td>
                                <td><span class="genre-badge">{{ c.genre }}</span></td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                {% else %}
                <div style="text-align: center; padding: 40px 20px; color: #64748b;">
                    Henüz kanal yüklenmedi.<br>
                    Yukarıdaki "Kendi M3U Dosyanı Yükle" bölümünden dosyanı seçip yükle.
                </div>
                {% endif %}
            </div>
        </div>

        <div class="box" style="border-color: #2563eb;">
            <h2>M3U Link Kopyala</h2>
            <div style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;">
                Kullanıcı adı ve şifre yerine kendi bilgilerini yaz.
            </div>
            <div class="url-display" onclick="this.select();">
                http://{{ host }}/get.php?username=KULLANICI&password=SIFRE&type=m3u_plus
            </div>
        </div>

        <div style="text-align: center; margin-top: 25px; color: #475569; font-size: 0.8rem; border-top: 1px solid #1a2744; padding-top: 18px;">
            Xtream M3U Panel — v2.0
        </div>
    </div>
</body>
</html>
"""

# ============================================================
# ADMIN ROUTES (Korumalı)
# ============================================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    # Benzersiz kategori sayısını hesapla
    genres = set(ch.get('genre', 'Genel') for ch in DATA_STORE["channels"])
    
    return render_template_string(
        ADMIN_TEMPLATE,
        channels=DATA_STORE["channels"],
        users=DATA_STORE.get("users", []),
        host=request.host,
        msg=request.args.get('msg', ''),
        err=request.args.get('err', ''),
        genre_count=len(genres)
    )

@app.route('/')
def index():
    return redirect(url_for('admin_dashboard'))

# ---- M3U DOSYASINDAN YÜKLE (KENDİ DOSYAN) ----

@app.route('/admin/upload-m3u', methods=['POST'])
@admin_required
def upload_m3u():
    file = request.files.get('m3u_file')
    
    if not file or file.filename == '':
        return redirect(url_for('admin_dashboard', err='Lütfen bir M3U dosyası seç'))

    try:
        content = file.read().decode('utf-8', errors='ignore')
    except Exception as e:
        return redirect(url_for('admin_dashboard', err=f'Dosya okunamadı: {str(e)[:50]}'))

    # M3U ayrıştır
    channels = parse_m3u_content(content)

    if not channels:
        return redirect(url_for('admin_dashboard', err='Hiç kanal bulunamadı. Dosyanın geçerli bir M3U formatında olduğundan emin ol.'))

    DATA_STORE["channels"] = channels
    save_data(DATA_STORE)

    # Kategori sayısını bul
    genres = set(ch.get('genre', 'Genel') for ch in channels)

    return redirect(url_for('admin_dashboard', 
        msg=f'✅ {len(channels)} kanal başarıyla yüklendi! ({len(genres)} farklı kategori)'))

# ---- RANDOM KULLANICI ÜRET ----

@app.route('/admin/generate-users', methods=['POST'])
@admin_required
def generate_users():
    try:
        count = int(request.form.get('count', 5))
        if count < 1: count = 1
        if count > 100: count = 100
    except:
        count = 5

    DATA_STORE.setdefault("users", [])

    for _ in range(count):
        username = random_string(8)
        password = random_string(10)
        expiry = random_date(30, 62)  # 1-2 ay

        DATA_STORE["users"].append({
            "username": username,
            "password": password,
            "expiry": expiry,
            "is_active": True,
            "created_date": datetime.now().strftime('%Y-%m-%d')
        })

    save_data(DATA_STORE)
    return redirect(url_for('admin_dashboard', msg=f'✅ {count} adet random kullanıcı oluşturuldu'))

# ---- MANUEL KULLANICI İŞLEMLERİ ----

@app.route('/admin/add-user', methods=['POST'])
@admin_required
def add_user():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    expiry = request.form.get('expiry', '2026-12-31')

    if not username or not password:
        return redirect(url_for('admin_dashboard', err='Kullanıcı adı ve şifre gerekli'))

    DATA_STORE.setdefault("users", [])

    # Varsa güncelle
    for u in DATA_STORE["users"]:
        if u["username"] == username:
            u["password"] = password
            u["expiry"] = expiry
            u["is_active"] = True
            save_data(DATA_STORE)
            return redirect(url_for('admin_dashboard', msg=f'Kullanıcı "{username}" güncellendi'))

    DATA_STORE["users"].append({
        "username": username,
        "password": password,
        "expiry": expiry,
        "is_active": True,
        "created_date": datetime.now().strftime('%Y-%m-%d')
    })
    save_data(DATA_STORE)
    return redirect(url_for('admin_dashboard', msg=f'Kullanıcı "{username}" eklendi'))

@app.route('/admin/delete-user/<username>')
@admin_required
def delete_user(username):
    DATA_STORE.setdefault("users", [])
    DATA_STORE["users"] = [u for u in DATA_STORE["users"] if u["username"] != username]
    save_data(DATA_STORE)
    return redirect(url_for('admin_dashboard', msg=f'Kullanıcı "{username}" silindi'))

@app.route('/admin/toggle-user/<username>')
@admin_required
def toggle_user(username):
    DATA_STORE.setdefault("users", [])
    for u in DATA_STORE["users"]:
        if u["username"] == username:
            u["is_active"] = not u.get("is_active", True)
            save_data(DATA_STORE)
            break
    return redirect(url_for('admin_dashboard'))

# ============================================================
# XTREAM M3U ENDPOINT (Herkese Açık)
# ============================================================

@app.route('/get.php')
def get_m3u_xtream():
    username = request.args.get('username', '')
    password = request.args.get('password', '')
    output_type = request.args.get('type', 'm3u')

    # Kullanıcı doğrulama
    users = DATA_STORE.get("users", [])
    user = None
    for u in users:
        if u["username"] == username and u["password"] == password:
            if not u.get("is_active", True):
                return jsonify({"error": "User disabled"}), 403
            try:
                expiry = datetime.strptime(u["expiry"], "%Y-%m-%d")
                if expiry < datetime.now():
                    return jsonify({"error": "Subscription expired"}), 403
            except:
                pass
            user = u
            break

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    channels = DATA_STORE.get("channels", [])

    # M3U çıktısı
    lines = ['#EXTM3U']

    for ch in channels:
        tvg_id = f'tvg_{ch["id"]}'
        tvg_name = ch.get('name', 'Channel')
        tvg_logo = ch.get('logo', '')
        group = ch.get('genre', 'General')
        stream_url = ch.get('url', '')

        lines.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{tvg_name}" '
            f'tvg-logo="{tvg_logo}" group-title="{group}",{tvg_name}'
        )
        lines.append(stream_url)

    output = '\n'.join(lines)

    resp = app.response_class(output, mimetype='application/x-mpegurl')
    resp.headers['Content-Disposition'] = f'attachment; filename="xtream_{username}.m3u"'
    resp.headers['Access-Control-Allow-Origin'] = '*'
    return resp

# ============================================================
# ÇALIŞTIR
# ============================================================

if __name__ == '__main__':
    if not os.path.exists(DB_FILE):
        save_data(DATA_STORE)

    print("=" * 60)
    print("  XTREAM M3U PANEL")
    print("  Admin Panel : http://0.0.0.0:5000/admin")
    print("  Admin Giriş : admin / ekber20132014")
    print("  M3U Link    : http://0.0.0.0:5000/get.php?username=...&password=...&type=m3u_plus")
    print("=" * 60)

    app.run(host='0.0.0.0', port=5000, debug=True)
