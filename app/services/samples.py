"""Original teaching notes. Reference links are for follow-up reading only."""

NOTES = [
    (
        "RAG and retrieval",
        "https://arxiv.org/abs/2005.11401",
        "Retrieval-augmented generation (RAG) retrieves relevant passages from a collection before a language model writes an answer. Providing the model with those passages can ground claims in specific evidence. The model can still make mistakes if retrieval misses a key source or the answer misreads it.",
    ),
    (
        "Checking citations",
        "https://arxiv.org/abs/2305.14627",
        "In a RAG system, numbered citations help readers trace each claim to a retrieved passage. The model uses source IDs assigned after retrieval. A citation can point to a real source and still be wrong. Readers need to compare each claim with the actual passage.",
    ),
    (
        "TF-IDF and cosine similarity",
        "https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction",
        "TF-IDF weights a term by its frequency in a document and how uncommon it is across the collection. Cosine similarity compares the direction of the query vector with each passage vector. A lexical search can miss synonyms with no matching terms.",
    ),
    (
        "Index lookups in SQLite",
        "https://www.sqlite.org/queryplanner.html",
        "A SQLite index keeps an ordered structure of key values and row references. For a selective lookup, the database can find the relevant keys without scanning every row. Maintaining an index consumes space and adds work to inserts and updates.",
    ),
    (
        "SQLite transactions",
        "https://www.sqlite.org/lang_transaction.html",
        "A SQLite transaction groups database writes into one unit. A commit saves the changes and a rollback can undo uncommitted changes. Separate connections may read concurrently, while SQLite permits only one writer at a time.",
    ),
    (
        "Precision and recall",
        "https://scikit-learn.org/stable/modules/model_evaluation.html#precision-recall-f-measure-metrics",
        "Precision is the fraction of returned results that are relevant. Recall is the fraction of all relevant items that were returned. Retrieving more passages can increase recall while lowering precision if many extra results are irrelevant.",
    ),
]


def sample_documents():
    return [dict(title=t, url=u, content=c, kind="sample") for t, u, c in NOTES]
