import os
import sys
from pathlib import Path

import pytest

os.environ["OPENAI_API_KEY"] = ""
for name in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "DATABASE_URL", "FRONTEND_URL"):
    os.environ.pop(name, None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

@pytest.fixture(autouse=True)
def private_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TWENTY_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("OPENAI_API_KEY", "")
