"""Keyword retrieval over the policy articles. Small on purpose: swap in embeddings in phase 5."""
import math
import re
from collections import Counter
from pathlib import Path

POLICY_DIR = Path(__file__).parent / "policies"


def _tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _load():
    docs = []
    for path in sorted(POLICY_DIR.glob("*.md")):
        text = path.read_text()
        docs.append({"id": path.stem, "title": text.splitlines()[0].lstrip("# "), "text": text,
                     "tf": Counter(_tokens(text))})
    return docs


DOCS = _load()
DF = Counter(t for d in DOCS for t in d["tf"])


def search_policy(query, k=2):
    scores = []
    for d in DOCS:
        score = sum(d["tf"][t] / (1 + d["tf"][t]) * math.log(1 + len(DOCS) / DF[t])
                    for t in set(_tokens(query)) if t in d["tf"])
        scores.append((score, d))
    top = [d for s, d in sorted(scores, key=lambda x: -x[0])[:k] if s > 0]
    return [{"id": d["id"], "title": d["title"], "text": d["text"]} for d in top]
