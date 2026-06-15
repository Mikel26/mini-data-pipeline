"""Shared pytest fixtures: sample API payloads loaded from tests/fixtures/."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def frankfurter_sample() -> dict[str, Any]:
    return json.loads((FIXTURES / "frankfurter_sample.json").read_text())


@pytest.fixture
def coingecko_sample() -> list[dict[str, Any]]:
    return json.loads((FIXTURES / "coingecko_sample.json").read_text())
