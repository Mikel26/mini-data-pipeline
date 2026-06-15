"""Unit tests for the Frankfurter extractor (HTTP mocked, no network)."""

from __future__ import annotations

from typing import Any

from pytest_httpx import HTTPXMock

from pipeline.extract.frankfurter import FrankfurterExtractor


def test_extract_ok(httpx_mock: HTTPXMock, frankfurter_sample: dict[str, Any]) -> None:
    httpx_mock.add_response(json=frankfurter_sample)
    data = FrankfurterExtractor().extract()
    assert data["base"] == "USD"
    assert "EUR" in data["rates"]


def test_extract_retries_then_succeeds(
    httpx_mock: HTTPXMock, frankfurter_sample: dict[str, Any]
) -> None:
    # First call fails (500), retry succeeds.
    httpx_mock.add_response(status_code=500)
    httpx_mock.add_response(json=frankfurter_sample)
    data = FrankfurterExtractor().extract()
    assert data["base"] == "USD"
