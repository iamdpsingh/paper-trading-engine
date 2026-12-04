import json
from datetime import UTC, datetime
from pathlib import Path

import pytest


@pytest.fixture
def example():
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())


@pytest.fixture
def spec():
    return json.loads((Path(__file__).resolve().parents[1] / "examples/strategy.json").read_text())


@pytest.fixture
def history():
    return json.loads((Path(__file__).resolve().parents[1] / "examples/history.json").read_text())


@pytest.fixture
def clock():
    values = [datetime(2026, 12, 4, 12, 0, 0, tzinfo=UTC)]
    return values, lambda: values[0]
