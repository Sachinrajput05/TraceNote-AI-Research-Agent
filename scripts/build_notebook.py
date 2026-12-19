"""Rebuild a standalone Colab notebook from the current application sources."""

import json
from pathlib import Path
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "TraceNote_Colab.ipynb"
cells = []


def add(kind, source, form=False):
    cell = {
        "cell_type": kind,
        "metadata": {},
        "id": f"trace-{len(cells):02}",
        "source": dedent(source).strip().splitlines(keepends=True),
    }
    if kind == "code":
        cell.update(outputs=[], execution_count=None)
        if form:
            cell["metadata"]["cellView"] = "form"
    cells.append(cell)


add(
    "markdown",
    """
# TraceNote · AI Web Research Agent
**Run a local Qwen research assistant in this notebook.** No account key, public tunnel or separate project upload is needed.

1. In Colab, select a GPU runtime if available. CPU works more slowly.
2. Choose **Runtime → Run all**. Setup installs dependencies in the current runtime. The first Qwen request downloads around 3.1 GB of weights from Hugging Face. Use a fresh runtime for best results.
3. Inspect the answer mode and numbered evidence in the demo. Change the question and source in the research cell, then rerun just that cell.

The sample uses built-in study notes. Only **web** sends the question to a search provider. **url** reads one public HTML page. History lives in temporary runtime storage. Download any report you want to keep before disconnecting.
""",
)

paths = sorted((ROOT / "app").rglob("*.py")) + sorted((ROOT / "frontend" / "web").glob("*"))
paths += [
    ROOT / p
    for p in (
        "requirements.txt",
        "requirements-ai.txt",
        "scripts/__init__.py",
        "scripts/evaluate.py",
    )
]
bundle = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in paths}
add(
    "code",
    """#@title 1 · Set up the project and its dependencies
import os, sys, tempfile, subprocess, socket, time
from pathlib import Path

# A readable source snapshot keeps this notebook independent of a repository URL.
# Rebuild from the repository with python -m scripts.build_notebook
files = {
"""
    + "".join(f"    {name!r}: {data!r},\n" for name, data in bundle.items())
    + """}
if "trace_root" not in globals():
    trace_root = Path(tempfile.mkdtemp(prefix="tracenote-"))
for name, body in files.items():
    target = trace_root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
print("Installing dependencies. This can take a few minutes…", flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                "-r", "requirements-ai.txt"], cwd=trace_root, check=True)
print("Project files ready at", trace_root)
""",
    True,
)

add(
    "code",
    """#@title 2 · Start the private API, then check retrieval and SQLite
import requests
if "trace_server" in globals() and trace_server.poll() is None:
    trace_server.terminate()
    trace_server.wait(timeout=30)
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    trace_port = probe.getsockname()[1]
base = f"http://127.0.0.1:{trace_port}"
log_path = trace_root/"server.log"
env = dict(os.environ, DATABASE_URL="sqlite:///./research.db", ANSWER_MODE="qwen",
           HF_HUB_DOWNLOAD_TIMEOUT="180", HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
           TOKENIZERS_PARALLELISM="false", USE_PLAYWRIGHT="false")
with log_path.open("w") as log:
    trace_server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.api:app", "--host", "127.0.0.1",
         "--port", str(trace_port)], cwd=trace_root, env=env,
        stdout=log, stderr=subprocess.STDOUT)
for _ in range(120):
    if trace_server.poll() is not None:
        break
    try:
        if requests.get(base+"/health", timeout=2).json().get("status") == "ok":
            break
    except requests.RequestException:
        pass
    time.sleep(1)
else:
    raise RuntimeError(log_path.read_text()[-1400:])
if trace_server.poll() is not None:
    raise RuntimeError(log_path.read_text()[-1400:])
def research(question, source="sample", mode="qwen", url="", count=3):
    req = dict(query=question, source=source, mode=mode, max_results=count)
    if source == "url":
        req["url"] = url
    r = requests.post(base+"/research", json=req, timeout=1800)
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    return r.json()

probe_result = research("What is TF-IDF?", mode="extractive")
probe_url = base+"/sessions/"+str(probe_result["session_id"])
assert probe_result["sources"] and requests.get(probe_url,timeout=10).json() == probe_result
requests.delete(probe_url, timeout=10).raise_for_status()
print("PASS · API, retrieval, SQLite save, read and delete")
""",
    True,
)

add(
    "markdown",
    """
## Ask a question
Keep **sample** for the first run. Then try **web** with your own English query or **url** with a public HTML link. If search is unavailable, change the source to **sample** and ask about RAG, TF-IDF, SQLite or precision and recall.

**qwen** means the model produced a cited answer. **extractive** displays a short excerpt from each matching source. If the model falls back to excerpts, the warning explains why. The first model download may take several minutes.
""",
)
add(
    "code",
    """#@title 3 · Run research
question = "How does RAG use citations?" #@param {type:"string"}
source = "sample" #@param ["sample", "web", "url"]
mode = "qwen" #@param ["qwen", "extractive"]
public_url = "https://docs.python.org/3/library/sqlite3.html" #@param {type:"string"}
max_results = 3 #@param {type:"slider", min:1, max:8, step:1}

print("Running", mode, "with", source, "evidence…", flush=True)
report = None
try:
    report = research(question, source, mode, public_url, max_results)
except (RuntimeError, requests.RequestException) as exc:
    print(str(exc)[:500])
    print("If web search is unavailable, use sample notes. If the server stopped, rerun cell 2.")
if report:
    print("ANSWER MODE:", report["mode"])
    if report["warning"]:
        print("Notice:", report["warning"])
    print("\\n" + report["answer"] + "\\n")
    for doc in report["sources"]:
        print(f"[{doc['id']}] {doc['title']} · {doc['kind']} · similarity {doc['score']:.3f}")
        print(doc["excerpt"])
        print(doc["url"], "\\n")
    print("Research details:", report["stats"])
    if mode == "qwen" and report["mode"] == "extractive":
        print("Local log file:", log_path)
""",
    True,
)
add(
    "code",
    """#@title 4 · Open the full workspace inside Colab
try:
    from google.colab import output
    output.serve_kernel_port_as_iframe(trace_port, height=820)
except (ImportError, AttributeError, RuntimeError):
    print("The embedded preview is unavailable here. The research cell above works independently.")
""",
    True,
)
add(
    "code",
    """#@title 5 · Evaluate retrieval on 12 small examples
subprocess.run([sys.executable, "-m", "scripts.evaluate"], cwd=trace_root, check=True)
print("This measures passage ranking on six sample notes. It does not measure factual accuracy.")
""",
    True,
)
add(
    "code",
    """#@title 6 · Save the last research cell’s report
download = False #@param {type:"boolean"}
if report:
    import json
    output_path = trace_root/f"report-{report['session_id']}.json"
    output_path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Saved in this runtime:", output_path)
    if download:
        from google.colab import files as colab_files
        colab_files.download(str(output_path))
    else:
        print("Tick download and rerun this cell to save a copy to your device.")
else:
    print("Run the research cell successfully first.")
""",
    True,
)
add(
    "markdown",
    """
### Troubleshooting
- If the preview is blank, use the research form in cell 3. It talks to the same API.
- If memory is low, rerun step 2 and select **extractive** in step 3. This works without model inference.
- A new runtime may need to download the weights again. Stop the server with `trace_server.terminate()` when you finish.
- Open the cited passages and verify the claims yourself. Sample notes contain original examples and further-reading links.
""",
)
doc = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "colab": {"name": OUT.name, "provenance": []},
        "language_info": {"name": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Created {OUT.name} with {len(cells)} cells.")
