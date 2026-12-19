"""A deliberately small, auditable retrieval check on original study notes."""

from app.services.retrieval import retrieve
from app.services.samples import sample_documents

CASES = [
    ("How does retrieval-augmented generation work?", "RAG and retrieval"),
    ("How can readers check citations?", "Checking citations"),
    ("What does cosine similarity compare?", "TF-IDF and cosine similarity"),
    ("Does a SQLite index take up space?", "Index lookups in SQLite"),
    ("When can I rollback SQLite changes?", "SQLite transactions"),
    ("Explain precision and recall", "Precision and recall"),
    ("How many writers can update at once?", "SQLite transactions"),
    ("How does a language model use retrieved passages?", "RAG and retrieval"),
    ("What if two words are synonyms?", "TF-IDF and cosine similarity"),
    ("Which data structure avoids scanning all rows?", "Index lookups in SQLite"),
    ("Can citations be wrong?", "Checking citations"),
    ("How much of the relevant set was returned?", "Precision and recall"),
]


def evaluate():
    ranks = []
    for query, expected in CASES:
        ranked = [x["title"] for x in retrieve(query, sample_documents(), top_k=3)]
        rank = ranked.index(expected) + 1 if expected in ranked else 0
        ranks.append(rank)
        print(f"{rank or 'miss'} | {query} | target: {expected}")
    n = len(ranks)
    print(
        f"Queries: {n} | Hit@1: {ranks.count(1) / n:.3f} | Hit@3: {sum(bool(r) for r in ranks) / n:.3f} | MRR@3: {sum(1 / r for r in ranks if r) / n:.3f}"
    )


if __name__ == "__main__":
    evaluate()
