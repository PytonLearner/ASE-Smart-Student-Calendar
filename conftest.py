import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import settings  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def data_ready():
    """Generează datele (F3) dacă nu există, ca testele să ruleze și pe un clone curat."""
    if not (settings.PROCESSED_DIR / "clustering_dataset.csv").exists():
        from run_pipeline import STEPS
        for _, step in STEPS:
            step()


@pytest.fixture(scope="session")
def kg(data_ready):
    from ai_models.knowledge_graph import KnowledgeGraph, load_events
    return KnowledgeGraph(*load_events(include_app_events=False))