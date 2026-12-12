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

## Activer le mode LLM (Mistral)

1. **Créer la clé API** : connecte-toi sur [La Plateforme Mistral](https://console.mistral.ai)
   (attention : l'abonnement Le Chat et la facturation API La Plateforme sont deux choses
   séparées ; l'API est en crédits pay-as-you-go, une carte peut être demandée).
   Va dans **API Keys** → **Create new key** → nomme-la `portfolio` → copie-la
   immédiatement (affichée une seule fois, format longue chaîne aléatoire).
2. **Ne la commit JAMAIS** : ne la colle dans aucun fichier du repo, ne la mets pas dans
   le chat. Le serveur ne la lit que via la variable d'environnement `MISTRAL_API_KEY`
   (`server.py` : `os.environ.get(...)`), et `render.yaml` déclare cette variable avec
   `sync: false` (valeur à saisir uniquement dans le dashboard Render, jamais dans le YAML).
   `.gitignore` exclut `.env`.
3. **La définir sur Render** : dashboard → ton service → **Environment** → ajoute
   `MISTRAL_API_KEY` en variable **secrete**, et éventuellement `MISTRAL_MODEL`
   (voir ci-dessous). Redéploie.
4. **Vérifier** : `GET /api/health` renvoie `{"llm": true}` et `POST /api/chat` renvoie
   `"mode": "llm"`.

**Modèle recommandé** : `mistral-small-latest` (Mistral Small 4) — ~0,15 $/1M tokens en
entrée, 0,60 $/1M en sortie. Avec des contextes RAG courts et `max_tokens=400`, une
conversation coûte quelques centimes de dollar au pire. C'est le défaut du projet
(variable `MISTRAL_MODEL`). `mistral-medium-latest` est déprécié (oct. 2026) et
`mistral-large-latest` est inutilement cher pour ce cas d'usage.

**Protection contre les abus** (déjà en place + recommandé) :
- limite de 30 requêtes/min/IP et messages plafonnés à 1000 caractères côté serveur ;
- `max_tokens=400`, température 0,3, et un prompt système qui interdit au modèle de
  répondre hors de la base de connaissances fournie ;
- **plafond de dépenses** : dans la console Mistral → **Workspace → Usage/Limits**,
  définis un budget mensuel max (ex : 5 $) pour qu'une utilisation malveillante ne
  coûte jamais plus que ça ;
- le plan gratuit Render s'endort après 15 min d'inactivité.

**Test en local sans exposer la clé** (dans ton propre terminal, la clé reste chez toi) :
```bash
set MISTRAL_API_KEY=ta_cle        # Windows
python server.py                   # le log indique "LLM: activé"
```

## Personnalisation rapide

- Couleurs : variables CSS en haut de `public/css/style.css` (`:root`).
- Textes de l'interface (boutons, sections, chat) : dictionnaire `I18N` dans `public/js/app.js`.
