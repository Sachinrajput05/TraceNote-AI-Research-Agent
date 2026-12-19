# Retrieval evaluation

The question here is whether the expected note ranks first. This check is deliberately small enough for a reviewer to inspect. It evaluates a single step of the system.

## Reproduce

```bash
python -m scripts.evaluate
```

The script ranks the six built-in notes for each of 12 hand-written English questions. Every case has one expected note. The script prints each rank or miss and uses a cutoff of three.

| Metric | Observed result | Meaning |
| --- | ---: | --- |
| Hit@1 | 11/12 | Expected note was first |
| Hit@3 | 11/12 | Expected note appeared in the first three |
| MRR@3 | 0.917 | Mean reciprocal rank with zero for misses |

The study notes and cases were designed together. These figures are a regression check on known examples. They say little about new websites, other languages or factual accuracy.

## Investigate the miss

The query “How many writers can update at once?” targets the note about SQLite transactions. The passage says “one writer at a time.” The relevant words differ in grammatical form. The current word-level representation missed the note. Compare a stemmed or character n-gram retriever on a separate held-out question set before choosing a replacement. Track unrelated matches as well as recall.

## Check the full answer separately

1. Run `python -m scripts.check_qwen` after installing AI dependencies. It exits with an error if the app falls back to excerpts.
2. Read each generated claim and open its citation. Record whether the passage fully supports the claim, partly supports it or gives insufficient evidence.
3. Run a new web query. Record how many results were pages and how many were snippets. Reruns may differ because providers and websites change.
4. Try an unrelated question in sample mode. Report when the system lacks evidence instead of counting abstentions as correct generated answers.

The automated tests cover API and persistence behavior, parsing, retrieval, error handling and mocked generation. A normal CI run does not download model weights or use the live web.
