# Contributing

Use a fresh Python 3.11–3.13 environment and install `requirements-dev.txt`.
Run these checks from the repository root before opening a pull request.

```sh
python -m pytest -q
python -m scripts.evaluate
ruff check app frontend scripts tests
node --check frontend/web/main.js
python -m scripts.build_notebook
```

Keep external HTTP calls and model downloads out of the default test suite. Use temporary databases and fake provider responses in tests. Commit the regenerated notebook when you edit the application, its dependencies, or the evaluation cases. Clear any runtime output and keep credentials, model files and research history out of Git.

In your pull request, describe one user-visible change, how you checked it and any trade-offs.
