# TraceNote · AI Web Research Agent

Ask a question, inspect the sources behind the answer and save the result as a research note. TraceNote pairs a local **Qwen2.5-1.5B-Instruct** model with a Python retrieval pipeline. It needs no paid LLM API key.

**[Colab notebook](notebooks/TraceNote_Colab.ipynb) · [Architecture and API](docs/DEVELOPMENT.md) · [Retrieval evaluation](docs/EVALUATION.md) · [Test record](docs/VERIFICATION.md)**

![TraceNote workspace showing web search, model selection and three sample questions](docs/images/workspace.png)

## A 60-second demo

1. Pick **How does RAG use citations?** on the starting screen. This selects the bundled sample notes so the first demo is reproducible.
2. Choose **Qwen 2.5** for local generation, or **Excerpts** for a quick run without downloading a model. Select **Research**.
3. Click a numbered citation. Compare the claim to the passage, inspect the similarity score and open the reference if needed.
4. Download the Markdown report and reopen the saved question from the sidebar.
5. Edit the question and change the source to **Search web** or **Public URL**. Check **Research details** for page and snippet counts.

The example below is a real local model run on sample notes. The first sentence overstates what citations can guarantee. The expanded note shows why a reader must still check each claim.

![Local model answer with numbered citations and the corresponding passage expanded](docs/images/answer.png)

## Run in Google Colab

Download [TraceNote_Colab.ipynb](notebooks/TraceNote_Colab.ipynb). Open [Google Colab](https://colab.research.google.com/), choose **File → Upload notebook** and select the notebook. A GPU is useful when available. Select **Runtime → Run all**.

The notebook contains the application source. It starts a private local API, checks SQLite, tries a Qwen query and runs a small retrieval evaluation. The research form works independently of the optional embedded browser view. Change the question or source and rerun cell 3. Download reports before the runtime closes.

## Run locally

Use Python 3.11–3.13. Open a terminal in the extracted folder containing this README.

```bash
python -m venv .venv
```

Activate the environment in Windows PowerShell with `.venv\Scripts\Activate.ps1`. On macOS or Linux use `source .venv/bin/activate`.

**With local Qwen**

```bash
python -m pip install -r requirements-ai.txt
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

**Lightweight excerpts demo**

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

Open **[localhost:8000](http://127.0.0.1:8000)**. The same process serves the interface and API. Select **Excerpts** for the lightweight install. No environment file is required. The optional [.env.example](.env.example) documents available settings.

The first model request downloads about 3.1 GB of weights from [Hugging Face](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct). Allow additional disk space for PyTorch and more memory for inference. CPU generation can be slow. CUDA is selected automatically when available. For an existing local model directory set `QWEN_MODEL` before starting the server. One worker keeps a single model in memory.

### Optional Streamlit client

Keep FastAPI running. In another terminal with the same environment active, run the following commands.

```bash
python -m pip install -r requirements-ui.txt
python -m streamlit run frontend/streamlit_app.py
```

## How research works

| Stage | Implementation | What the user sees |
| --- | --- | --- |
| Collect | DDGS search, a public HTML URL, or built-in notes | Origin of each item |
| Extract | Requests, BeautifulSoup and Trafilatura | Fetched page or labeled search snippet |
| Retrieve | Overlapping passages, TF-IDF, cosine similarity and deduplication | Up to five ranked sources |
| Answer | Local Qwen or short source excerpts | Actual answer mode and warnings |
| Check | Validate numeric IDs against the ranked list | Clickable references to saved passages |
| Save | FastAPI, SQLAlchemy and SQLite | History, deletion and Markdown export |

When retrieval finds no match the app reports insufficient evidence. If Qwen fails to load or returns unverifiable citation numbers, the service can return labeled excerpts. Inspect the response's **mode** and **warning** fields. The app checks that IDs resolve. It cannot tell whether every claim is true.

## Example API request

With the server running, use the interactive [API docs](http://127.0.0.1:8000/docs) or run this Python snippet.

```python
import requests

result = requests.post(
    "http://127.0.0.1:8000/research",
    json={"query": "How does a SQLite index speed up lookups?",
          "source": "sample", "mode": "extractive", "max_results": 3},
    timeout=30,
)
result.raise_for_status()
report = result.json()
print(report["mode"], report["answer"])
for item in report["sources"]:
    print(item["id"], item["kind"], item["title"])
```

## Tests and evaluation

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.evaluate
ruff check app frontend scripts tests
```

With the AI dependencies installed, run `python -m scripts.check_qwen` to require an actual cited model answer. The regular test suite uses controlled inputs without model or external search calls. GitHub Actions runs the Python checks on pushes and pull requests.

On a small set of **12 hand-written queries over six sample notes**, the expected passage ranked first for **11 queries**. The miss involved “writers” versus “writer” and illustrates a limitation of lexical retrieval. See the [cases and methodology](docs/EVALUATION.md) before interpreting the result.

## Repository map

| Path | Purpose |
| --- | --- |
| [app/services](app/services) | Search, extraction, ranking, model execution and report assembly |
| [app/api.py](app/api.py) | Endpoints and local web server |
| [frontend/web](frontend/web) | Responsive HTML, CSS and JavaScript client |
| [frontend/streamlit_app.py](frontend/streamlit_app.py) | Optional Python interface |
| [tests](tests) | Unit and API integration tests |
| [scripts](scripts) | Retrieval evaluation, real-model check and notebook generator |

## Responsible use

This is a local, single-user project. Keep it private while running. Search requests go to third-party providers and websites. Use only permitted public sources, respect site terms and avoid confidential queries. An unavailable page may leave just a search snippet. Check sources for accuracy and context before quoting an answer.

The original project used a hosted LLM option. This version uses local Qwen and excerpts. Existing SQLite sessions remain readable with a legacy label. OCR is available as a local helper. See the [development guide](docs/DEVELOPMENT.md) for upgrade details, browser rendering, Docker and remaining limitations.

## License

The application code is provided under the [MIT License](LICENSE). Model weights are downloaded separately and governed by the [Qwen model license](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/main/LICENSE).
