from __future__ import annotations

from dataclasses import dataclass
from typing import List

from ddgs import DDGS


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    query: str


class WebSearchTool:
    def __init__(self, max_results: int = 8) -> None:
        self.max_results = max_results

    def search(self, query: str) -> List[SearchResult]:
        results: List[SearchResult] = []
        with DDGS() as ddgs:
            raw_results = ddgs.text(query, max_results=self.max_results)
            for item in raw_results:
                href = item.get("href") or item.get("url")
                if not href:
                    continue
                results.append(
                    SearchResult(
                        title=item.get("title", "Untitled"),
                        url=href,
                        snippet=item.get("body", ""),
                        query=query,
                    )
                )
        return results
