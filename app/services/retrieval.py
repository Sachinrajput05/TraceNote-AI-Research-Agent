"""Rank passages by cosine similarity and keep one passage per distinct source."""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.chunking import chunk_text


def retrieve(query: str, documents: list[dict], top_k: int = 5) -> list[dict]:
    candidates = []
    for doc in documents:
        for part in chunk_text(doc.get("content", "")):
            candidates.append(
                {
                    "text": part,
                    "title": doc.get("title", ""),
                    "url": doc.get("url", ""),
                    "kind": doc.get("kind", "page"),
                }
            )
    if not candidates or top_k < 1:
        return []
    vectorizer = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), sublinear_tf=True, max_features=50000
    )
    try:
        matrix = vectorizer.fit_transform([item["text"] for item in candidates])
    except ValueError as exc:
        if "empty vocabulary" in str(exc):
            return []
        raise
    scores = cosine_similarity(vectorizer.transform([query]), matrix)[0]
    selected, urls, passages = [], set(), set()
    for index in scores.argsort(kind="stable")[::-1]:
        item = candidates[index]
        key = re.sub(r"\W+", " ", item["text"].casefold()).strip()
        if scores[index] <= 0 or item["url"] in urls or key in passages:
            continue
        selected.append(
            dict(item, score=round(float(scores[index]), 6), id=len(selected) + 1)
        )
        urls.add(item["url"])
        passages.add(key)
        if len(selected) >= top_k:
            break
    return selected
