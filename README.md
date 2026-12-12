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

## Personnalisation rapide

- Couleurs : variables CSS en haut de `public/css/style.css` (`:root`).
- Textes de l'interface (boutons, sections, chat) : dictionnaire `I18N` dans `public/js/app.js`.
