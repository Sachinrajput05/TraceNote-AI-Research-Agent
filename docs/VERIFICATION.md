# Verification record

Checked on 19 December 2026 in a Linux workspace with Python 3.12.16, PyTorch 2.9.1 CPU, Transformers 4.57.6, scikit-learn 1.8.0 and FastAPI 0.141.1. Results reflect that environment. Dependency versions, model output and web results can vary.

| Check | Observed outcome |
| --- | --- |
| `python -m pytest -q` | 40 passed. Two dependency deprecation warnings from AnyIO and Starlette. |
| Qwen inference | Loaded the actual Qwen2.5-1.5B-Instruct safetensors locally. A sample RAG question returned a Qwen answer with two resolving citation IDs. |
| Live search | A Python programming language query returned HTTP 200, two search snippets, zero fully fetched pages and a Qwen answer with a citation. A subsequent read returned the same saved report. |
| HTML and URL handling | Controlled tests exercised extraction, disallowed targets, redirects and robots rules. Full-page retrieval through the live app was not confirmed in this environment. |
| Browser | Headless Chromium opened the workspace, ran a sample, followed a citation, exported Markdown, reopened history and deleted a record. Desktop and 390-pixel layouts were checked. |
| Optional Streamlit client | Streamlit AppTest ran a sample query in excerpts mode against the API and loaded the history list. |
| Notebook | The notebook passed schema validation. Its code cells ran in sequence on a local Python runtime using downloaded model files, including inference, SQLite checks, evaluation and report export. Google Colab's hosted runtime, GPU and embedded preview were not tested. |
| Evaluation | Hit@1 of 11/12 on the bundled examples. See [evaluation notes](EVALUATION.md). |

The GitHub workflow is included for future runs. No GitHub Actions result is claimed. Docker, optional Playwright page rendering and OCR were not exercised. The browser UI test is separate from the optional rendering service.

## Repeat the checks

Run `python -m pip install -r requirements-dev.txt` followed by `python -m pytest -q` and `python -m scripts.evaluate`. Install the AI dependencies and use `python -m scripts.check_qwen` for a real model check. The model may generate different wording across devices. Inspect each returned passage and confirm that the answer is supported.

To repeat the UI check, open the site on localhost, choose the first sample card and run Research. Follow one citation, download the Markdown file, reopen the question from history and delete the report. Switch to web search and inspect the page and snippet counts before describing the result.
