# Portfolio interactif — Ahmed Hadi Goni Boulama

Portfolio bilingue **FR/EN** avec **agent IA (chatbot RAG)** adossé à une base de
connaissances personnelle (profil, projets, expériences, compétences).

- **Front** : HTML/CSS/JS vanilla (aucun build) dans `public/`
- **Back** : `server.py`, **zéro dépendance** (bibliothèque standard Python uniquement)
- **Chatbot** : RAG local (TF-IDF + cosine) sur `data/knowledge-base.json` — **100% gratuit** ;
  si la variable d'environnement `MISTRAL_API_KEY` est définie, les réponses sont générées
  par un LLM Mistral à partir des mêmes fiches (mode « grounded RAG »)
- **Déploiement** : prêt pour **Render** (`render.yaml` inclus), plan gratuit suffisant

## Lancer en local

```bash
cd portfolio
python server.py
# → http://localhost:8000
```

## Modifier le contenu

Tout le contenu est dans `data/` — aucun code à toucher :

| Fichier | Contenu |
|---|---|
| `data/profile.json` | Identité, contact, résumé, compétences, formation, langues, intérêts |
| `data/projects.json` | Projets (titre, description, détails, métriques, technos) en FR + EN |
| `data/experience.json` | Expériences professionnelles en FR + EN |
| `data/knowledge-base.json` | Fiches Q/R du chatbot (tags + exemples de questions + réponse FR/EN) |

Le CV téléchargeable est `public/assets/CV-Ahmed-Hadi-Goni-Boulama.pdf` (remplace-le par ta dernière version).

Pour enrichir le chatbot : ajoute une fiche dans `knowledge-base.json` avec un `id`, des
`tags`, des exemples de questions `q.fr` / `q.en` et une réponse `a.fr` / `a.en`.

## CV en téléchargement contrôlé (anti-accès direct)

Le bouton « Télécharger mon CV » ne sert **pas** le PDF directement :
1. le visiteur saisit son email (+ nom, société) → `POST /api/cv/request` ;
2. une **notification push** est envoyée au propriétaire avec des liens **Approuver / Refuser** ;
3. une fois approuvé, le visiteur reclique sur le bouton et obtient le PDF (`GET /api/cv/download`, cookie de session).

Le PDF n'est **pas dans le repo** (`private/` est gitignoré) : sur Render, l'ajouter via
**Settings → Secret Files** (ex : `/etc/secrets/CV-Ahmed-Boulama.pdf`) puis définir
`CV_PATH=/etc/secrets/CV-Ahmed-Boulama.pdf`.

Notifications (gratuites, cumulables) — chaque canal configuré est utilisé :
- **Email (SMTP)** : ex. Gmail → active la 2FA → "Mots de passe d'application" sur
  myaccount.google.com → définis sur Render : `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`,
  `SMTP_USER=ton@gmail.com`, `SMTP_PASSWORD=<mot de passe d'appli 16 caractères>` (secret),
  `MAIL_TO=ahmedgoniboulama@gmail.com` ;
- **Email via Resend** (100 mails/jour gratuits, sans domaine vérifié) : clé `RESEND_API_KEY`
  sur https://resend.com (secret sur Render). En tier gratuit, l'envoi n'est possible que
  vers l'email du compte Resend — donc réservé aux notifs vers toi, pas vers les visiteurs ;
- **ntfy.sh** (push téléphone, 2 min) : app ntfy.sh + topic secret `NTFY_TOPIC=cv-ahmed-x7k2` ;
- **Telegram** : `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` (bot via @BotFather).

Sans aucun canal configuré, les demandes restent dans les logs Render. À l'approbation,
le **visiteur est aussi prévenu par email** (best effort, nécessite SMTP ou domaine Resend vérifié).

Autres variables : `ADMIN_TOKEN` (généré et affiché dans les logs si absent — le définir
en secret sur Render), `PUBLIC_URL` (ex : `https://portfolio-ahmed.onrender.com`, pour les
liens d'approbation dans les notifications). Admin : `GET /api/cv/requests?token=<ADMIN_TOKEN>`.

## Pousser sur GitHub

```bash
cd portfolio
git init
git add .
git commit -m "Portfolio interactif avec chatbot RAG"
git branch -M main
git remote add origin https://github.com/HGBAhmed/portfolio.git   # adapte le nom du repo
git push -u origin main
```

Crée d'abord le repo (vide) sur GitHub : https://github.com/new → nom suggéré : `portfolio`.

## Déployer sur Render (gratuit)

1. Push le code sur GitHub (étape ci-dessus).
2. Sur https://dashboard.render.com → **New + → Blueprint** → connecte ton repo GitHub.
3. Render détecte `render.yaml` : valide, le service `portfolio-ahmed` se crée (plan **Free**).
4. L'URL publique est du type `https://portfolio-ahmed.onrender.com` — à mettre sur ton LinkedIn.

**Option LLM (payant)** : dans le dashboard Render → service → **Environment** → ajoute
`MISTRAL_API_KEY` (clé sur https://console.mistral.ai). Sans clé, le chatbot fonctionne
en mode RAG local, sans coût. Le service gratuit s'endort après 15 min d'inactivité
(le premier chargement prend ~30 s).

## Activer le mode LLM (gratuit recommandé)

Le chatbot fonctionne déjà sans clé (RAG local). Pour des réponses rédigées par un LLM,
choisis UN provider et définis ses variables d'environnement **sur Render uniquement**
(dashboard → service → Environment, variables **secrètes**) :

| Provider | `LLM_PROVIDER` | Clé gratuite ? | Carte bancaire | Modèle par défaut | Limites gratuites (déc. 2026) |
|---|---|---|---|---|---|
| **Google AI Studio (recommandé)** | `gemini` | ✅ oui | ❌ non | `gemini-2.5-flash` | 15 req/min, 1 500 req/jour, 1M tokens/min |
| Groq | `groq` | ✅ oui (`gsk_...`) | ❌ non | `llama-3.3-70b-versatile` | 10 req/min, 100 req/jour |
| OpenRouter | `openrouter` | ✅ modèles `:free` | ❌ non | `google/gemini-2.5-flash-lite:free` | 20 req/min, 50 req/jour |
| Mistral (payant) | `mistral` | ❌ crédits payants | ✅ souvent | `mistral-small-latest` | selon crédits achetés |

Variables : `LLM_PROVIDER`, `LLM_API_KEY` (secrète), `LLM_MODEL` (optionnel).
`MISTRAL_API_KEY`/`MISTRAL_MODEL` restent acceptés (rétrocompatibilité).

**Obtenir une clé gratuite Gemini (recommandé)** :
1. Connecte-toi avec un compte Google sur https://aistudio.google.com
2. **Get API key** → **Create API key** (projet gratuit) → copie la clé (affichée une seule fois).
3. Sur Render : `LLM_PROVIDER=gemini`, `LLM_API_KEY=<ta clé>` (secrète), `LLM_MODEL=gemini-2.5-flash` (déjà dans `render.yaml`).

**Sécurité** : ne commit JAMAIS la clé (le serveur ne la lit que via `os.environ`,
`render.yaml` utilise `sync: false`, `.env` est gitignoré). Personne ne peut la lire
sur GitHub. Le serveur limite à 15 req/min/IP en mode LLM (sous les limites gratuites),
plafonne les entrées à 1000 caractères et les sorties à 400 tokens, et le prompt système
interdit au modèle de répondre hors base de connaissances. En cas d'erreur API, le chatbot
retombe automatiquement sur le RAG local. Vérification : `GET /api/health` → `{"llm": true,
"provider": "gemini", ...}` et `POST /api/chat` → `"mode": "llm"`.

**Test en local sans exposer la clé** (dans ton propre terminal uniquement) :
```bash
set LLM_PROVIDER=gemini
set LLM_API_KEY=ta_cle        # Windows - la clé reste sur ta machine
python server.py               # le log indique "LLM: gemini/gemini-2.5-flash"
```

## Personnalisation rapide

- Couleurs : variables CSS en haut de `public/css/style.css` (`:root`).
- Textes de l'interface (boutons, sections, chat) : dictionnaire `I18N` dans `public/js/app.js`.
