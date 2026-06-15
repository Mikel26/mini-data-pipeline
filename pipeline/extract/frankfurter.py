"""Frankfurter API client — daily FX rates for a base currency."""

from __future__ import annotations

from typing import Any, ClassVar

import httpx

from pipeline.config import get_settings
from pipeline.extract.base import BaseExtractor
from pipeline.utils.logging import get_logger
from pipeline.utils.retry import with_retry

log = get_logger(__name__)


class FrankfurterExtractor(BaseExtractor[dict[str, Any]]):
    """Fetch the latest FX rates from https://api.frankfurter.app."""

    source: ClassVar[str] = "frankfurter"

    def __init__(self, base_currency: str = "USD") -> None:
        self.base_currency = base_currency
        self.base_url = get_settings().frankfurter_base_url

    @with_retry(max_attempts=3)
    def extract(self) -> dict[str, Any]:
        url = f"{self.base_url}/latest"
        log.info("extract.request", source=self.source, url=url, base=self.base_currency)
        resp = httpx.get(
            url,
            params={"base": self.base_currency},
            timeout=get_settings().http_timeout,
            follow_redirects=True,
        )
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        log.info("extract.ok", source=self.source, n_rates=len(data.get("rates", {})))
        return data
