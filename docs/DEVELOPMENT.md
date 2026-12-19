# Design and development notes

## Request lifecycle

The web interface and optional Streamlit client call the same FastAPI application. The notebook starts a loopback server in a child process, so repeated questions share one loaded model. The browser receives JSON and renders external text as plain text. It never interprets model replies as HTML.

```mermaid
flowchart TD
    Q[Question and source choice] --> A[FastAPI validation]
    A --> W[DDGS search]
    A --> U[Public URL]
    A --> N[Built-in sample notes]
    W --> F[Page policy checks]
    U --> F
    F -->|Allowed HTML| P[Parse readable text]
    F -->|Page unavailable for search result| S[Label provider snippet or skip]
    P --> C[Overlapping passages]
    S --> C
    N --> C
    C --> R[TF-IDF and cosine ranking]
    R -->|Matches| E[Deduplicate and assign IDs]
    R -->|No matches| X[No evidence response]
    E -->|Local inference| L[Qwen]
    L --> V{Citation IDs resolve?}
    V -->|Yes| D[(SQLite)]
    V -->|Failed after eligible retry| B[Source excerpts]
    E -->|Excerpts mode| B
    B --> D
    X --> D
    D --> T[Report with expandable evidence]
```

## Why the implementation behaves this way

- **Local Qwen.** The default model is pinned to a Hugging Face revision in `app/services/local_llm.py`. It uses Transformers with safetensors and remote model code disabled. Only the answer runs locally. Search providers receive web queries and page hosts receive requests. No OpenAI or Groq client is used.
- **One model per process.** A lazy cache and a lock prevent two concurrent generations from loading duplicate models in one process. Keep a single Uvicorn worker for the demo. An API health response checks the service and installed packages. Only a successful Qwen request checks model inference.
- **Memory bounds.** The page reader limits HTML bytes and retained text. The ranker divides documents into windows of 125 words with a 22-word overlap. Prompt construction limits each passage to 740 characters. The inference service enforces a 4,096-token input ceiling and a configurable output budget. The UI displays the full selected passage.
- **Relevance.** TF-IDF uses word unigrams and bigrams with sublinear term frequency. The vectorizer fits on passages and transforms the query. Results use descending cosine similarity, drop zero scores, and keep one passage per URL and normalized text. A score measures lexical overlap. It does not represent confidence in a claim. One passage per URL can omit details in long pages.
- **Source identity.** IDs are assigned after ranking. The UI, prompt, exported report and saved session use that same list. Built-in note URLs are further reading. Snippets come from search results, so they may omit context. The UI distinguishes both from fetched articles.
- **Generation.** A short example demonstrates the citation style. When all evidence consists of snippets, the prompt asks for one sentence. Longer answers with missing or unknown numeric IDs get one shorter attempt. A missing model, invalid output or runtime error triggers labeled excerpts. No passages means no model call. Numeric-ID checks cannot verify whether a source entails a claim.
- **Persistence.** The service stores the query, answer, selected passages and report metadata in a single SQLite transaction. The separate metadata table allows the original tables to remain readable. Older reports are labeled because their source order was not captured. Back up the original database before reusing it.
- **Privacy.** Report history is shared by everyone with access to the same server. Deletion removes database records. Downloaded reports and backups must be managed separately. A browser cancellation stops the client waiting. A running server job may still finish and save a session.

## API contract

| Resource | Behavior |
| --- | --- |
| GET /health | Service status, configured mode and dependency detection |
| POST /research | Process a question and save a report |
| POST /sources | Fetch one public HTML page without saving a report |
| GET /sessions?limit=20 | Most recent questions, timestamps and source counts |
| GET /sessions/{id} | Saved answer, evidence, warning and timings |
| DELETE /sessions/{id} | Remove a report and linked passages |

The research payload accepts a **query** of 3–600 characters, **max_results** of 1–10, **source** of web, sample or url, and **mode** of qwen or extractive. Only the url option accepts and requires the **url** field. Retrieval keeps at most five sources. The server returns HTTP 503 for a search-provider failure, HTTP 422 for invalid input or unreadable direct sources, and HTTP 404 for missing history. Inspect the **mode** and **warning** on HTTP 200 responses.

## Boundaries and next steps

1. Operate on permitted public HTML. Keep the app on localhost. URL checks reject nonpublic DNS results, embedded credentials and nonstandard ports. HTTP redirects are rechecked. DNS changes and browser subrequests still require an isolated network boundary before deployment.
2. The Requests reader checks robots rules with bounded reads, enforces a delay, and skips uncertain responses. A missing robots file is treated as no published rule. A site may impose other restrictions. Respect its terms. The optional renderer has a different network surface and should only be used with trusted public pages.
3. Web content may contain misleading instructions. The model has no tool execution permission. Review every claim before relying on it.
4. Before sharing a server, add per-user authorization, network egress filtering, resource quotas, a job queue and data retention controls. Do not expose this local build through a public tunnel.
5. The benchmark is English-focused. Add independently labeled queries, multilingual evaluation, longer-document tests and citation-support review before making broader quality claims.

## Optional utilities

The original local OCR helper remains available as Python code. The old HTTP endpoint that accepted an arbitrary server path has been removed. Install Tesseract separately and install `pytesseract pillow` in the environment. Call `app.services.ocr.extract_text_from_image` with an image you own.

For optional rendering, install `playwright`, run `python -m playwright install chromium`, set `USE_PLAYWRIGHT=true` and restart. The renderer limits requests to the page host. Some sites will lose content. The default demo uses Requests.

The lightweight Dockerfile runs excerpts mode only. From the root, build with `docker build -t tracenote .` and run `docker run --rm -p 127.0.0.1:8000:8000 -v trace-data:/data tracenote`. The standard Python installation supports Qwen.
