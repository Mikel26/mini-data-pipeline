"""Unit tests for the CoinGecko extractor (HTTP mocked, no network)."""

from __future__ import annotations

from typing import Any

from pytest_httpx import HTTPXMock

from pipeline.extract.coingecko import CoinGeckoExtractor


def test_extract_ok(httpx_mock: HTTPXMock, coingecko_sample: list[dict[str, Any]]) -> None:
    httpx_mock.add_response(json=coingecko_sample)
    data = CoinGeckoExtractor(per_page=5).extract()
    assert isinstance(data, list)
    assert data[0]["id"] == "bitcoin"
    assert len(data) == 5
