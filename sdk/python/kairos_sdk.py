"""KAIROS Python SDK — thin async client for the KAIROS HTTP API."""
from __future__ import annotations

__version__ = "0.1.0"

import os
from dataclasses import dataclass
from typing import Any

import httpx


DEFAULT_BASE_URL = "https://api.kairos.fyi"


@dataclass
class KairosClient:
    """Async client for the KAIROS context API.

    Usage:
        async with KairosClient(base_url="http://localhost:8080") as k:
            profile = await k.profile("0xd8da...")
            bio = await k.biography("0xd8da...")
            ctx = await k.context("0xd8da...")
    """

    base_url: str = DEFAULT_BASE_URL
    api_key: str | None = None
    timeout: float = 60.0
    _client: httpx.AsyncClient | None = None

    def __post_init__(self):
        if self.api_key is None:
            self.api_key = os.environ.get("KAIROS_API_KEY")

    async def __aenter__(self):
        headers = {"User-Agent": f"kairos-sdk-python/{__version__}"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        self._client = httpx.AsyncClient(
            base_url=self.base_url.rstrip("/"),
            headers=headers,
            timeout=self.timeout,
        )
        return self

    async def __aexit__(self, *exc):
        if self._client:
            await self._client.aclose()
            self._client = None

    def _ensure(self) -> httpx.AsyncClient:
        if self._client is None:
            raise RuntimeError("KairosClient must be used as async context manager")
        return self._client

    async def health(self) -> dict[str, Any]:
        r = await self._ensure().get("/health")
        r.raise_for_status()
        return r.json()

    async def chains(self) -> dict[str, Any]:
        r = await self._ensure().get("/chains")
        r.raise_for_status()
        return r.json()

    async def profile(
        self,
        address: str,
        *,
        chains: list[str] | None = None,
        fresh: bool = False,
        tx_limit: int = 1000,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"tx_limit": tx_limit}
        if chains:
            params["chains"] = ",".join(chains)
        if fresh:
            params["fresh"] = "true"
        r = await self._ensure().get(f"/profile/{address}", params=params)
        r.raise_for_status()
        return r.json()

    async def biography(
        self,
        address: str,
        *,
        chains: list[str] | None = None,
        fresh: bool = False,
        tx_limit: int = 1000,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"tx_limit": tx_limit}
        if chains:
            params["chains"] = ",".join(chains)
        if fresh:
            params["fresh"] = "true"
        r = await self._ensure().get(f"/biography/{address}", params=params)
        r.raise_for_status()
        return r.json()

    async def context(
        self,
        address: str,
        *,
        chains: list[str] | None = None,
        fresh: bool = False,
        tx_limit: int = 1000,
    ) -> dict[str, Any]:
        """Combined profile + biography in one call."""
        params: dict[str, Any] = {"tx_limit": tx_limit}
        if chains:
            params["chains"] = ",".join(chains)
        if fresh:
            params["fresh"] = "true"
        r = await self._ensure().get(f"/context/{address}", params=params)
        r.raise_for_status()
        return r.json()
