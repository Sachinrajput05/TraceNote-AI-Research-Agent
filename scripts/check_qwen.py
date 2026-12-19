"""Explicit real-model smoke test. May download weights on first use."""

from app.services.answer import answer_with_status
from app.services.retrieval import retrieve
from app.services.samples import sample_documents


def main():
    query = "How does RAG use citations?"
    passages = retrieve(query, sample_documents())
    result = answer_with_status(query, passages, "qwen")
    print(result["mode"], result["answer"], sep="\n")
    if result["mode"] != "qwen":
        raise SystemExit(result["warning"] or "No model answer returned.")
    print("Generated locally. Check factual support against the following notes.")
    for doc in passages:
        print(f"[{doc['id']}] {doc['text']}")


if __name__ == "__main__":
    main()
