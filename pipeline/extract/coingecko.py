"""CoinGecko public API client — top-N crypto markets snapshot."""

from __future__ import annotations

from typing import Any, ClassVar

import httpx

from pipeline.config import get_settings
from pipeline.extract.base import BaseExtractor
from pipeline.utils.logging import get_logger
from pipeline.utils.retry import with_retry

log = get_logger(__name__)


class CoinGeckoExtractor(BaseExtractor[list[dict[str, Any]]]):
    """Fetch the top crypto markets by market cap from CoinGecko."""

    source: ClassVar[str] = "coingecko"

    def __init__(
        self,
        vs_currency: str = "usd",
        per_page: int | None = None,
        order: str = "market_cap_desc",
    ) -> None:
        settings = get_settings()
        self.base_url = settings.coingecko_base_url
        self.vs_currency = vs_currency
        self.per_page = per_page or settings.coingecko_per_page
        self.order = order

    @with_retry(max_attempts=3)
    def extract(self) -> list[dict[str, Any]]:
        url = f"{self.base_url}/coins/markets"
        params: dict[str, str | int] = {
            "vs_currency": self.vs_currency,
            "order": self.order,
            "per_page": self.per_page,
            "page": 1,
            "sparkline": "false",
        }
        log.info("extract.request", source=self.source, url=url, per_page=self.per_page)
        resp = httpx.get(
            url,
            params=params,
            timeout=get_settings().http_timeout,
            follow_redirects=True,
        )
        resp.raise_for_status()
        data: list[dict[str, Any]] = resp.json()
        log.info("extract.ok", source=self.source, n_coins=len(data))
        return data
