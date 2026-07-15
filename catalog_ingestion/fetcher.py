import asyncio
import logging
from pathlib import Path

import httpx


class Fetcher:
    def __init__(self, timeout: float, retries: int, delay: float, user_agent: str):
        self.timeout, self.retries, self.delay = timeout, retries, delay
        self.client = httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={"User-Agent": user_agent})

    async def close(self): await self.client.aclose()

    async def get(self, url: str) -> httpx.Response:
        for attempt in range(self.retries + 1):
            try:
                response = await self.client.get(url)
                if response.status_code not in {429, 500, 502, 503, 504}: response.raise_for_status(); return response
            except httpx.HTTPError:
                if attempt == self.retries: raise
            await asyncio.sleep(min(60, self.delay * (2 ** attempt)))
        raise RuntimeError(f"Unable to fetch {url}")

    async def text(self, url: str, raw_path: Path | None = None) -> str:
        response = await self.get(url); text = response.text
        if raw_path: raw_path.parent.mkdir(parents=True, exist_ok=True); raw_path.write_text(text, encoding="utf-8")
        await asyncio.sleep(self.delay); return text
