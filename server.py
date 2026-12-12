"""Portfolio d'Ahmed Hadi Goni Boulama — serveur zéro dépendance (bibliothèque standard uniquement).

Sert le site statique (public/) et l'API du chatbot :
  POST /api/chat  {"message": "...", "lang": "fr"|"en"}  -> {"answer", "sources", "lang", "mode"}
  GET  /api/health -> {"status": "ok"}

Modes du chatbot :
  - par défaut : RAG local (rag.py), 100% gratuit, aucune clé requise ;
  - si la variable d'environnement MISTRAL_API_KEY est définie : les meilleures fiches
    de la base de connaissances sont envoyées comme contexte à un modèle Mistral.

Lancement :  python server.py   (PORT env utilisé par Render, 8000 en local)
"""

import json
import os
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from rag import RAGEngine, detect_lang

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
DATA_DIR = os.path.join(BASE_DIR, "data")
PORT = int(os.environ.get("PORT", "8000"))

MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "").strip()
MISTRAL_MODEL = os.environ.get("MISTRAL_MODEL", "mistral-small-latest")

rag = RAGEngine()

MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".webmanifest": "application/manifest+json",
    ".woff2": "font/woff2",
}

# Rate limiting simple : 30 requêtes / minute / IP sur /api/chat
_RATE = {}
_RATE_LIMIT = 30
_RATE_WINDOW = 60


def _rate_ok(ip):
    now = time.time()
    times = [t for t in _RATE.get(ip, []) if now - t < _RATE_WINDOW]
    if len(times) >= _RATE_LIMIT:
        _RATE[ip] = times
        return False
    times.append(now)
    _RATE[ip] = times
    return True


def call_mistral(query, lang, context):
    """Appelle l'API Mistral avec la base de connaissances comme contexte (RAG)."""
    system = {
        "fr": (
            "Tu es l'assistant IA du portfolio d'Ahmed Hadi Goni Boulama. "
            "Réponds UNIQUEMENT à partir du contexte fourni ci-dessous (base de connaissances). "
            "Si le contexte ne contient pas la réponse, dis-le honnêtement et propose de contacter Ahmed par email. "
            "Réponds en français, de façon concise, naturelle et professionnelle (2-5 phrases)."
        ),
        "en": (
            "You are the AI assistant of Ahmed Hadi Goni Boulama's portfolio. "
            "Answer ONLY from the context provided below (knowledge base). "
            "If the context does not contain the answer, say so honestly and suggest emailing Ahmed. "
            "Answer in English, concise, natural and professional (2-5 sentences)."
        ),
    }[lang]
    payload = {
        "model": MISTRAL_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": f"Contexte (base de connaissances) :\n{context}\n\nQuestion du visiteur : {query}"},
        ],
        "temperature": 0.3,
        "max_tokens": 400,
    }
    req = urllib.request.Request(
        "https://api.mistral.ai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {MISTRAL_API_KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def handle_chat(message, lang=None):
    lang = lang if lang in ("fr", "en") else detect_lang(message)
    local = rag.answer(message, lang=lang)
    if MISTRAL_API_KEY and local["mode"] != "fallback":
        try:
            context = rag.contexts_for_llm(message, lang)
            text = call_mistral(message, lang, context)
            return {"answer": text, "sources": local["sources"], "lang": lang, "mode": "llm"}
        except Exception:
            pass  # retombe sur la réponse RAG locale
    return local


class Handler(BaseHTTPRequestHandler):
    server_version = "Portfolio/1.0"

    def log_message(self, fmt, *args):  # log concis
        print("%s - %s" % (self.address_string(), fmt % args))

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _safe_path(self, root, url_path):
        rel = os.path.normpath(url_path).lstrip("/\\")
        full = os.path.realpath(os.path.join(root, rel))
        root_real = os.path.realpath(root)
        if full.startswith(root_real + os.sep) or full == root_real:
            return full
        return None

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            return self._send_json({"status": "ok", "llm": bool(MISTRAL_API_KEY)})
        if path.startswith("/data/"):
            full = self._safe_path(DATA_DIR, path[len("/data/"):])
            if full and os.path.isfile(full):
                return self._send_file(full)
            return self._send_json({"error": "not found"}, 404)
        if path == "/" or path == "":
            return self._send_file(os.path.join(PUBLIC_DIR, "index.html"))
        full = self._safe_path(PUBLIC_DIR, path)
        if full and os.path.isfile(full):
            return self._send_file(full)
        return self._send_json({"error": "not found"}, 404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/chat":
            return self._send_json({"error": "not found"}, 404)
        if not _rate_ok(self.client_address[0]):
            return self._send_json({"error": "rate limit exceeded, réessaie dans une minute."}, 429)
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8")
            payload = json.loads(raw or "{}")
        except Exception:
            return self._send_json({"error": "invalid json body"}, 400)
        message = str(payload.get("message", "")).strip()
        if not message:
            return self._send_json({"error": "message is required"}, 400)
        if len(message) > 1000:
            return self._send_json({"error": "message too long (max 1000 chars)"}, 400)
        lang = payload.get("lang")
        try:
            result = handle_chat(message, lang)
        except Exception as e:
            return self._send_json({"error": f"chat error: {e}"}, 500)
        return self._send_json(result)


if __name__ == "__main__":
    print(f"Portfolio en ligne sur http://localhost:{PORT}  (LLM: {'activé' if MISTRAL_API_KEY else 'désactivé — mode RAG local'})")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
