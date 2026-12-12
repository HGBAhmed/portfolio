"""Portfolio d'Ahmed Boulama - serveur zéro dépendance (bibliothèque standard uniquement).

Sert le site statique (public/) et l'API du chatbot :
  POST /api/chat  {"message": "...", "lang": "fr"|"en"}  -> {"answer", "sources", "lang", "mode"}
  GET  /api/health -> {"status": "ok", "llm": bool, "provider": ..., "model": ...}

Modes du chatbot :
  - par défaut : RAG local (rag.py), 100% gratuit, aucune clé requise ;
  - si une clé LLM est fournie en variable d'environnement : les meilleures fiches
    de la base de connaissances sont envoyées comme contexte au modèle (RAG "grounded").

Providers LLM supportés (variable LLM_PROVIDER) :
  - gemini     : Google AI Studio, tier GRATUIT sans carte (https://aistudio.google.com -> API keys)
                 modèle par défaut : gemini-2.5-flash
  - groq       : tier gratuit sans carte (https://console.groq.com), clé gsk_...
                 modèle par défaut : llama-3.3-70b-versatile
  - openrouter : modèles ":free" (https://openrouter.ai), clé gratuite
                 modèle par défaut : google/gemini-2.5-flash-lite:free
  - mistral    : payant, crédits La Plateforme (https://console.mistral.ai)
                 modèle par défaut : mistral-small-latest

Variables d'environnement :
  LLM_PROVIDER  gemini | groq | openrouter | mistral
  LLM_API_KEY   la clé du provider (JAMAIS dans le repo : Render -> Environment, variable secrète)
  LLM_MODEL     modèle (optionnel, défaut selon provider)
  MISTRAL_API_KEY / MISTRAL_MODEL  rétrocompatibilité (active le provider mistral)

Si l'appel LLM échoue, le serveur retombe automatiquement sur la réponse RAG locale.

Lancement :  python server.py   (PORT env utilisé par Render, 8000 en local)
"""

import hmac
import json
import os
import re
import secrets
import sys
import time
import urllib.parse
import urllib.request
import urllib.error
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from rag import RAGEngine, detect_lang

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
DATA_DIR = os.path.join(BASE_DIR, "data")
PORT = int(os.environ.get("PORT", "8000"))

# ---------- Configuration LLM ----------
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "").strip().lower()
LLM_API_KEY = os.environ.get("LLM_API_KEY", "").strip()
LLM_MODEL = os.environ.get("LLM_MODEL", "").strip()
# Rétrocompatibilité : MISTRAL_API_KEY seul active le provider mistral
if not LLM_API_KEY and os.environ.get("MISTRAL_API_KEY", "").strip():
    LLM_PROVIDER = LLM_PROVIDER or "mistral"
    LLM_API_KEY = os.environ["MISTRAL_API_KEY"].strip()
    LLM_MODEL = LLM_MODEL or os.environ.get("MISTRAL_MODEL", "").strip()

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "groq": "llama-3.3-70b-versatile",
    "openrouter": "google/gemini-2.5-flash-lite:free",
    "mistral": "mistral-small-latest",
}
if LLM_API_KEY and not LLM_PROVIDER:
    LLM_PROVIDER = "mistral"
LLM_MODEL = LLM_MODEL or DEFAULT_MODELS.get(LLM_PROVIDER, "")
LLM_ENABLED = bool(LLM_API_KEY and LLM_PROVIDER in DEFAULT_MODELS)
if LLM_API_KEY and LLM_PROVIDER not in DEFAULT_MODELS:
    print(f"ATTENTION: LLM_PROVIDER inconnu '{LLM_PROVIDER}' (attendu: {', '.join(DEFAULT_MODELS)}) - mode RAG local")
    LLM_ENABLED = False

rag = RAGEngine()

# ---------- CV en téléchargement contrôlé ----------
# Le PDF n'est PAS dans public/ : il est servi uniquement via /api/cv/download
# après approbation du propriétaire (liens approve/deny envoyés par notification).
CV_PATH = os.environ.get("CV_PATH", os.path.join(BASE_DIR, "private", "CV-Ahmed-Boulama.pdf"))
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "").strip()
_generated_admin_token = None
if not ADMIN_TOKEN:
    _generated_admin_token = secrets.token_urlsafe(24)
    ADMIN_TOKEN = _generated_admin_token
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").strip().rstrip("/")
CV_REQUESTS_FILE = os.path.join(DATA_DIR, "cv-requests.json")
CV_REQUESTS = {}          # id -> {email, name, company, status, created, download_token}
CV_RATE = {}              # rate limiting spécifique /api/cv/request : 5/min/IP
EMAIL_RE = re.compile(r"^[^@\s]{1,100}@[^@\s]{1,100}\.[^@\s]{1,100}$")

# Notification push (au choix, gratuits, sans carte) :
#   NTFY_TOPIC=cv-ahmed-xxxx            -> notif sur l'app ntfy.sh (téléphone)
#   TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID -> notif Telegram
# Notification par EMAIL (au choix) :
#   SMTP_HOST=smtp.gmail.com SMTP_PORT=587 SMTP_USER=... SMTP_PASSWORD=<mot de passe d'application>
#   ou RESEND_API_KEY=re_... (Resend, 100 mails/jour gratuits) avec MAIL_FROM / MAIL_TO
# Sans config : la demande est loguée (visible dans les logs Render) et listable via /api/cv/requests
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
SMTP_HOST = os.environ.get("SMTP_HOST", "").strip()
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587") or 587)
SMTP_USER = os.environ.get("SMTP_USER", "").strip()
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "").strip()
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "").strip()
MAIL_FROM = os.environ.get("MAIL_FROM", "").strip() or (f"Portfolio <{SMTP_USER}>" if SMTP_USER else "Portfolio <onboarding@resend.dev>")
MAIL_TO = os.environ.get("MAIL_TO", "").strip() or "ahmedgoniboulama@gmail.com"

try:
    with open(CV_REQUESTS_FILE, encoding="utf-8") as f:
        CV_REQUESTS = json.load(f)
except Exception:
    CV_REQUESTS = {}


def save_cv_requests():
    try:
        with open(CV_REQUESTS_FILE, "w", encoding="utf-8") as f:
            json.dump(CV_REQUESTS, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("sauvegarde demandes CV impossible (disque éphémère ?) :", e)


def send_email(to, subject, text):
    """Envoie un email via Resend (API) ou SMTP (Gmail, Outlook...). Lève une exception si non configuré."""
    if RESEND_API_KEY:
        _post_json("https://api.resend.com/emails",
                   {"from": MAIL_FROM, "to": [to], "subject": subject, "text": text},
                   {"Authorization": f"Bearer {RESEND_API_KEY}"})
        return
    if SMTP_HOST and SMTP_USER and SMTP_PASSWORD:
        import smtplib
        from email.message import EmailMessage
        msg = EmailMessage()
        msg["From"] = MAIL_FROM
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(text)
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as s:
            s.starttls()
            s.login(SMTP_USER, SMTP_PASSWORD)
            s.send_message(msg)
        return
    raise RuntimeError("aucun canal email configuré (SMTP_* ou RESEND_API_KEY)")


def notify(text, subject="Portfolio - demande de CV"):
    """Envoie la notification au propriétaire sur chaque canal configuré (email, ntfy, telegram), sinon log."""
    sent = False
    try:
        send_email(MAIL_TO, subject, text)
        sent = True
        print("notification email envoyée à", MAIL_TO)
    except Exception as e:
        print("email non envoyé:", e)
    if NTFY_TOPIC:
        try:
            req = urllib.request.Request(
                f"https://ntfy.sh/{NTFY_TOPIC}", data=text.encode("utf-8"), method="POST",
                headers={"Title": subject, "Tags": "briefcase", "Priority": "high"})
            urllib.request.urlopen(req, timeout=10).read()
            sent = True
        except Exception as e:
            print("ntfy erreur:", e)
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        try:
            _post_json(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                       {"chat_id": TELEGRAM_CHAT_ID, "text": f"{subject}\n{text}"}, {})
            sent = True
        except Exception as e:
            print("telegram erreur:", e)
    if not sent:
        print("NOTIFICATION (log Render):", text.replace("\n", " | "))


def cv_rate_ok(ip):
    now = time.time()
    times = [t for t in CV_RATE.get(ip, []) if now - t < 60]
    if len(times) >= 5:
        CV_RATE[ip] = times
        return False
    times.append(now)
    CV_RATE[ip] = times
    return True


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

# Rate limiting simple par IP sur /api/chat : on se cale sous les limites gratuites des providers
_RATE = {}
_RATE_LIMIT = 15 if LLM_ENABLED else 30   # req/min/IP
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


SYSTEM_PROMPTS = {
    "fr": (
        "Tu es l'assistant IA du portfolio d'Ahmed Boulama. "
        "Réponds UNIQUEMENT à partir du contexte fourni ci-dessous (base de connaissances). "
        "Si le contexte ne contient pas la réponse, dis-le honnêtement et propose de contacter Ahmed par email. "
        "Réponds en français, de façon concise, naturelle et professionnelle (2-5 phrases)."
    ),
    "en": (
        "You are the AI assistant of Ahmed Boulama's portfolio. "
        "Answer ONLY from the context provided below (knowledge base). "
        "If the context does not contain the answer, say so honestly and suggest emailing Ahmed. "
        "Answer in English, concise, natural and professional (2-5 sentences)."
    ),
}


def _post_json(url, payload, headers, timeout=25):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={**headers, "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_llm(query, lang, context):
    """Appelle le provider LLM configuré avec la base de connaissances comme contexte."""
    system = SYSTEM_PROMPTS[lang]
    user_msg = f"Contexte (base de connaissances) :\n{context}\n\nQuestion du visiteur : {query}"
    p = LLM_PROVIDER

    if p == "gemini":
        # API Generative Language : clé en query param, prompt système + question en un tour user
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{LLM_MODEL}:generateContent?key={LLM_API_KEY}"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": f"{system}\n\n{user_msg}"}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 400},
        }
        data = _post_json(url, payload, {})
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    if p == "mistral":
        url = "https://api.mistral.ai/v1/chat/completions"
        payload = {
            "model": LLM_MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user_msg}],
            "temperature": 0.3,
            "max_tokens": 400,
        }
        data = _post_json(url, payload, {"Authorization": f"Bearer {LLM_API_KEY}"})
        return data["choices"][0]["message"]["content"].strip()

    if p in ("groq", "openrouter"):  # API compatible OpenAI
        url = ("https://api.groq.com/openai/v1/chat/completions" if p == "groq"
               else "https://openrouter.ai/api/v1/chat/completions")
        payload = {
            "model": LLM_MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user_msg}],
            "temperature": 0.3,
            "max_tokens": 400,
        }
        headers = {"Authorization": f"Bearer {LLM_API_KEY}"}
        if p == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/HGBAhmed/portfolio"
            headers["X-Title"] = "Portfolio Ahmed Boulama"
        data = _post_json(url, payload, headers)
        return data["choices"][0]["message"]["content"].strip()

    raise ValueError(f"provider inconnu: {p}")


def handle_chat(message, lang=None):
    lang = lang if lang in ("fr", "en") else detect_lang(message)
    local = rag.answer(message, lang=lang)
    if LLM_ENABLED and local["mode"] != "fallback":
        try:
            context = rag.contexts_for_llm(message, lang)
            text = call_llm(message, lang, context)
            return {"answer": text, "sources": local["sources"], "lang": lang, "mode": "llm"}
        except Exception:
            pass  # retombe sur la réponse RAG locale
    return local


class Handler(BaseHTTPRequestHandler):
    server_version = "Portfolio/1.0"

    def log_message(self, fmt, *args):  # log concis, flush immédiat (visible en live dans les logs Render)
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)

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

    def _cookie(self, name):
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return None

    def _base_url(self):
        return PUBLIC_URL or f"http://{self.headers.get('Host', 'localhost')}"

    def _send_html(self, html, status=200):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _cv_serve_pdf(self):
        if not os.path.isfile(CV_PATH):
            return self._send_json({"error": "CV non configuré côté serveur (Secret File Render)"}, 404)
        with open(CV_PATH, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", 'attachment; filename="CV-Ahmed-Boulama.pdf"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path, _, qs = self.path.partition("?")
        query = urllib.parse.parse_qs(qs)
        if path == "/api/health":
            return self._send_json({
                "status": "ok",
                "llm": LLM_ENABLED, "provider": LLM_PROVIDER or None, "model": LLM_MODEL or None,
                "cv_gated": True,
                "notify": {
                    "email_smtp": bool(SMTP_HOST and SMTP_USER and SMTP_PASSWORD),
                    "resend": bool(RESEND_API_KEY),
                    "ntfy": bool(NTFY_TOPIC),
                    "telegram": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
                },
            })
        if path == "/api/cv/status":
            rid = self._cookie("cv_req")
            req = CV_REQUESTS.get(rid or "")
            return self._send_json({"status": req["status"] if req else "none"})
        if path == "/api/cv/download":
            rid = self._cookie("cv_req")
            req = CV_REQUESTS.get(rid or "")
            if req and req["status"] == "approved":
                return self._cv_serve_pdf()
            return self._send_json({"status": req["status"] if req else "none",
                                    "error": "CV verrouillé : demande en attente d'approbation ou non enregistrée"}, 403)
        if path in ("/api/cv/approve", "/api/cv/deny"):
            token = query.get("token", [""])[0]
            rid = query.get("id", [""])[0]
            if not hmac.compare_digest(token, ADMIN_TOKEN):
                return self._send_html("<h1>403</h1><p>Token admin invalide.</p>", 403)
            req = CV_REQUESTS.get(rid)
            if not req:
                return self._send_html("<h1>404</h1><p>Demande inconnue (redémarrage du serveur ?).</p>", 404)
            req["status"] = "approved" if path.endswith("approve") else "rejected"
            save_cv_requests()
            ok = req["status"] == "approved"
            notify(f"✅ CV {'approuvé' if ok else 'refusé'} pour {req.get('email')} ({req.get('name') or '-'}, {req.get('company') or '-'})")
            # préviens aussi le demandeur par email (best effort)
            if req.get("email"):
                try:
                    send_email(req["email"],
                               "Accès au CV approuvé" if ok else "Accès au CV refusé",
                               (f"Bonjour {req.get('name') or ''},\n\n"
                                f"votre demande d'accès au CV d'Ahmed Boulama a été {'approuvée' if ok else 'refusée'}.\n"
                                + (f"Retournez sur {self._base_url()} et recliquez sur « Télécharger mon CV » pour obtenir le PDF.\n\n" if ok else "")
                                + "Ahmed Boulama"))
                except Exception as e:
                    print("email visiteur non envoyé:", e)
            return self._send_html(
                f"<h1>{'✅ Demande approuvée' if ok else '❌ Demande refusée'}</h1>"
                f"<p>{req.get('email')} - {req.get('name') or ''} {req.get('company') or ''}</p>"
                f"<p>Le visiteur peut maintenant télécharger le CV depuis le portfolio.</p>")
        if path == "/api/cv/requests":
            token = query.get("token", [""])[0]
            if not hmac.compare_digest(token, ADMIN_TOKEN):
                return self._send_json({"error": "unauthorized"}, 403)
            out = [{k: v for k, v in r.items() if k != "download_token"} for r in CV_REQUESTS.values()]
            return self._send_json({"requests": sorted(out, key=lambda r: r.get("created", 0), reverse=True)})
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
        if path == "/api/cv/request":
            if not cv_rate_ok(self.client_address[0]):
                return self._send_json({"error": "trop de demandes, réessaie dans une minute."}, 429)
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            except Exception:
                return self._send_json({"error": "invalid json body"}, 400)
            email = str(payload.get("email", "")).strip()[:200]
            name = str(payload.get("name", "")).strip()[:100]
            company = str(payload.get("company", "")).strip()[:100]
            if not EMAIL_RE.match(email):
                return self._send_json({"error": "email invalide"}, 400)
            rid = uuid.uuid4().hex[:16]
            CV_REQUESTS[rid] = {"id": rid, "email": email, "name": name, "company": company,
                                "status": "pending", "created": time.time(),
                                "download_token": secrets.token_urlsafe(24)}
            save_cv_requests()
            base = self._base_url()
            notify(f"📄 Demande de téléchargement du CV\n"
                   f"Email : {email}\nNom : {name or '-'}   Société : {company or '-'}\n\n"
                   f"✅ Approuver : {base}/api/cv/approve?token={ADMIN_TOKEN}&id={rid}\n"
                   f"❌ Refuser   : {base}/api/cv/deny?token={ADMIN_TOKEN}&id={rid}")
            body = json.dumps({"status": "pending", "id": rid,
                               "message": "Demande envoyée à Ahmed. Reclique sur le bouton CV dès approbation."},
                              ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Set-Cookie", f"cv_req={rid}; Path=/; HttpOnly; SameSite=Lax")
            self.end_headers()
            self.wfile.write(body)
            return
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
    # stdout en line-buffering : chaque log de requête part immédiatement dans les logs Render
    # (sinon buffer par blocs de 8 Ko et les requêtes n'apparaissent qu'à l'arrêt du process)
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    if LLM_ENABLED:
        print(f"Portfolio sur http://localhost:{PORT}  (LLM: {LLM_PROVIDER}/{LLM_MODEL})")
    else:
        print(f"Portfolio sur http://localhost:{PORT}  (LLM: désactivé - mode RAG local gratuit)")
    print(f"CV en téléchargement contrôlé : {CV_PATH} ({'présent' if os.path.isfile(CV_PATH) else 'ABSENT - définir CV_PATH / Secret File Render'})")
    if _generated_admin_token:
        print(f"ADMIN_TOKEN généré (à définir en env sur Render) : {_generated_admin_token}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
