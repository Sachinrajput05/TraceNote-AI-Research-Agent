import os
import tempfile
from pathlib import Path

import pytest

# Set configuration before importing the app. Keep the developer's database intact.
_storage = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(_storage.name) / "test.db").as_posix()
os.environ["ANSWER_MODE"] = "extractive"


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.api import app
    from app.database import Base, engine

    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as api:
        yield api
    engine.dispose()
