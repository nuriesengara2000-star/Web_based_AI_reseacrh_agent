from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import requests
import trafilatura
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class PageContent:
    url: str
    title: str
    text: str
    error: Optional[str] = None


class PageFetcher:
    def __init__(self, timeout: int = 15) -> None:
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            )
        }

    def fetch(self, url: str) -> PageContent:
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            html = response.text

            extracted = trafilatura.extract(html, include_links=False, include_formatting=False)
            text = (extracted or "").strip()

            soup = BeautifulSoup(html, "html.parser")
            title = (soup.title.string or "Untitled").strip() if soup.title and soup.title.string else "Untitled"

            if not text:
                text = soup.get_text(separator="\n", strip=True)

            text = self._clean_text(text)
            if not text:
                return PageContent(url=url, title=title, text="", error="No readable text extracted")

            return PageContent(url=url, title=title, text=text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to fetch %s: %s", url, exc)
            return PageContent(url=url, title="Untitled", text="", error=str(exc))

    @staticmethod
    def _clean_text(text: str, max_chars: int = 12000) -> str:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        joined = "\n".join(lines)
        return joined[:max_chars]
