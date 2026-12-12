"""Moteur RAG (Retrieval-Augmented Generation) local, zéro dépendance.

Charge data/knowledge-base.json, vectorise chaque fiche (TF-IDF) et retrouve
les fiches les plus pertinentes pour une question, en français ou en anglais.
"""

import json
import math
import os
import re
import unicodedata

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STOPWORDS = set("""
a an and are as at be but by for from has have he her his i in is it its me my of on or our she so that the their them they this to was we were what when where which who why will with you your
au aujourd aujourd aux avec ce ces dans de des du elle en et est il je la le les leur lui ma mais mes moi mon ne nos notre on ou où par pour pas plus que qui sa se son sur ta te tes toi ton tu un une vos votre
""".split())

_WORD_RE = re.compile(r"[^a-z0-9]+")


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text


def tokenize(text):
    tokens = [t for t in _WORD_RE.split(normalize(text)) if len(t) >= 2 and t not in STOPWORDS]
    # Stemming léger : ajoute la forme singulière (projets -> projet, skills -> skill)
    out = []
    for t in tokens:
        out.append(t)
        if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            out.append(t[:-1])
    return out


def detect_lang(text):
    """Devine la langue d'une question : 'fr' par défaut, 'en' si majorité de stopwords anglais."""
    tokens = _WORD_RE.split(normalize(text))
    en = sum(1 for t in tokens if t in {"what", "who", "how", "why", "when", "where", "your", "you", "are", "the", "with", "for", "and", "this", "that", "your", "about"})
    fr = sum(1 for t in tokens if t in {"est", "que", "qui", "comment", "pourquoi", "quand", "avec", "dans", "pour", "les", "des", "une", "tu", "ton", "tes", "toi"})
    return "en" if en > fr else "fr"


class RAGEngine:
    def __init__(self, kb_path=None):
        kb_path = kb_path or os.path.join(BASE_DIR, "data", "knowledge-base.json")
        with open(kb_path, encoding="utf-8") as f:
            self.kb = json.load(f)
        self.entries = self.kb["entries"]
        # Document textuel de chaque fiche : tags + questions exemples + réponse (pondérés)
        self.docs = []
        for e in self.entries:
            # Pondération : tags et questions exemples pèsent plus que la réponse
            parts = e.get("tags", []) * 3
            for lang in ("fr", "en"):
                parts += e.get("q", {}).get(lang, []) * 3
                parts.append(e.get("a", {}).get(lang, ""))
            self.docs.append(" ".join(parts))
        self.doc_tokens = [tokenize(d) for d in self.docs]
        # IDF sur le corpus de fiches
        n = len(self.entries)
        df = {}
        for toks in self.doc_tokens:
            for t in set(toks):
                df[t] = df.get(t, 0) + 1
        self.idf = {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}
        self.doc_vecs = [self._vectorize(toks) for toks in self.doc_tokens]

    def _vectorize(self, tokens):
        tf = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        return {t: c * self.idf.get(t, 1.0) for t, c in tf.items()}

    @staticmethod
    def _cosine(a, b):
        if not a or not b:
            return 0.0
        dot = sum(v * b.get(t, 0.0) for t, v in a.items())
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        return dot / (na * nb) if na and nb else 0.0

    def search(self, query, top_k=3):
        qv = self._vectorize(tokenize(query))
        scored = [(self._cosine(qv, dv), i) for i, dv in enumerate(self.doc_vecs)]
        scored.sort(reverse=True)
        return [(self.entries[i], s) for s, i in scored[:top_k]]

    def answer(self, query, lang=None):
        """Retourne {answer, sources, lang, mode} — réponse locale (sans LLM)."""
        lang = lang if lang in ("fr", "en") else detect_lang(query)
        results = self.search(query)
        best_entry, best_score = results[0]
        threshold = 0.18
        if best_score < threshold:
            return {
                "answer": self.kb["meta"]["fallback"][lang],
                "sources": [],
                "lang": lang,
                "mode": "fallback",
                "score": round(best_score, 3),
            }
        parts = [best_entry["a"][lang]]
        sources = [best_entry["id"]]
        # Ajoute une 2e fiche si elle est presque aussi pertinente et parle d'un sujet différent
        if len(results) > 1:
            second_entry, second_score = results[1]
            if second_score >= 0.75 * best_score and second_entry["id"] != best_entry["id"]:
                parts.append(second_entry["a"][lang])
                sources.append(second_entry["id"])
        return {
            "answer": "\n\n".join(parts),
            "sources": sources,
            "lang": lang,
            "mode": "rag",
            "score": round(best_score, 3),
        }

    def contexts_for_llm(self, query, lang, top_k=3):
        """Renvoie les meilleures fiches sous forme de contexte textuel pour un LLM."""
        out = []
        for entry, score in self.search(query, top_k=top_k):
            if score < 0.12:
                continue
            out.append(f"[fiche: {entry['id']}] {entry['a'].get(lang, entry['a']['fr'])}")
        return "\n".join(out)
