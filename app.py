import hashlib
import os
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import qrcode
from flask import Flask, abort, jsonify, make_response, redirect, render_template, request, send_file
from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "instance", "tinylinks.db"))
BASE_URL = os.environ.get("BASE_URL", "").rstrip("/")
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
rate_events = {}

def connect_db():
    os.makedirs(os.path.dirname(DATABASE) or ".", exist_ok=True)
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect_db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS links (
            code TEXT PRIMARY KEY, original_url TEXT NOT NULL, created_at TEXT NOT NULL,
            expires_at TEXT, clicks INTEGER NOT NULL DEFAULT 0, owner_hash TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS clicks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, clicked_at TEXT NOT NULL
        )""")

def valid_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.hostname) and not parsed.username and not parsed.password

def base_url():
    return BASE_URL or request.url_root.rstrip("/")

def rate_limited():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    now = time.time()
    recent = [stamp for stamp in rate_events.get(ip, []) if now - stamp < 60]
    if len(recent) >= 12:
        rate_events[ip] = recent
        return True
    recent.append(now)
    rate_events[ip] = recent
    return False

def expired(row):
    if not row["expires_at"]:
        return False
    try:
        return datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc)
    except ValueError:
        return True

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; base-uri 'self'; frame-ancestors 'none'"
    return response

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.post("/api/links")
def create_link():
    if rate_limited():
        return jsonify(error="Too many links created. Please wait a minute and try again."), 429
    payload = request.get_json(silent=True) or {}
    original = (payload.get("url") or "").strip()
    alias = (payload.get("alias") or "").strip()
    if not valid_url(original):
        return jsonify(error="Enter a valid http:// or https:// URL."), 400
    if alias and (len(alias) > 24 or not alias.replace("-", "").replace("_", "").isalnum() or len(alias) < 3):
        return jsonify(error="Aliases must be 3–24 letters, numbers, underscores or hyphens."), 400
    days = payload.get("expiry_days")
    expires_at = None
    if days not in (None, "", 0, "0"):
        try:
            days = int(days)
            if days not in (1, 7, 30, 90):
                raise ValueError
            expires_at = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        except (TypeError, ValueError):
            return jsonify(error="Choose a valid expiry period."), 400
    owner_token = secrets.token_urlsafe(32)
    code = alias or secrets.token_urlsafe(5).replace("-", "").replace("_", "")[:7]
    with connect_db() as conn:
        for _ in range(5):
            if conn.execute("SELECT 1 FROM links WHERE lower(code)=lower(?)", (code,)).fetchone():
                if alias:
                    return jsonify(error="That custom alias is already taken."), 409
                code = secrets.token_urlsafe(6)[:8]
            else:
                break
        conn.execute("INSERT INTO links(code,original_url,created_at,expires_at,owner_hash) VALUES(?,?,?,?,?)",
                     (code, original, datetime.now(timezone.utc).isoformat(), expires_at,
                      hashlib.sha256(owner_token.encode()).hexdigest()))
    return jsonify(code=code, short_url=f"{base_url()}/{code}", original_url=original,
                   expires_at=expires_at, owner_token=owner_token), 201

@app.get("/api/links/<code>")
def link_stats(code):
    with connect_db() as conn:
        row = conn.execute("SELECT * FROM links WHERE code=?", (code,)).fetchone()
        if not row or expired(row):
            return jsonify(error="Link not found or expired."), 404
        clicks = conn.execute("SELECT clicked_at FROM clicks WHERE code=? ORDER BY id DESC LIMIT 10", (code,)).fetchall()
    return jsonify(code=code, short_url=f"{base_url()}/{code}", original_url=row["original_url"],
                   created_at=row["created_at"], expires_at=row["expires_at"],
                   click_count=row["clicks"], expired=False,
                   recent_clicks=[r["clicked_at"] for r in clicks])

@app.delete("/api/links/<code>")
def delete_link(code):
    payload = request.get_json(silent=True) or {}
    token = payload.get("owner_token", "")
    if not isinstance(token, str) or not token:
        return jsonify(error="A management token is required."), 401
    digest = hashlib.sha256(token.encode()).hexdigest()
    with connect_db() as conn:
        row = conn.execute("SELECT owner_hash FROM links WHERE code=?", (code,)).fetchone()
        if not row or not secrets.compare_digest(row["owner_hash"], digest):
            return jsonify(error="Invalid management token."), 403
        conn.execute("DELETE FROM clicks WHERE code=?", (code,))
        conn.execute("DELETE FROM links WHERE code=?", (code,))
    return jsonify(success=True)

@app.get("/api/links/<code>/qr")
def qr_code(code):
    with connect_db() as conn:
        row = conn.execute("SELECT code FROM links WHERE code=?", (code,)).fetchone()
    if not row:
        abort(404)
    from io import BytesIO
    image = qrcode.make(f"{base_url()}/{code}")
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return send_file(output, mimetype="image/png")

@app.get("/<code>")
def visit(code):
    if code in {"favicon.ico", "robots.txt"}:
        abort(404)
    with connect_db() as conn:
        row = conn.execute("SELECT original_url,expires_at FROM links WHERE code=?", (code,)).fetchone()
        if not row or expired(row):
            return render_template("not_found.html"), 404
        now = datetime.now(timezone.utc).isoformat()
        conn.execute("UPDATE links SET clicks=clicks+1 WHERE code=?", (code,))
        conn.execute("INSERT INTO clicks(code,clicked_at) VALUES(?,?)", (code, now))
    return redirect(row["original_url"], code=302)

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
