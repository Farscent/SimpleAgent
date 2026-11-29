import json
from pathlib import Path
import pytest
from src.agents import DailyDishAgent


@pytest.fixture
def pairs():
    return json.loads((Path(__file__).parent / "synthetic_faq.json").read_text())


@pytest.fixture
def restaurant(pairs):
    return DailyDishAgent(pairs=pairs)
