from __future__ import annotations

import logging
import os
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional, Tuple

from .fetch import PageContent, PageFetcher
from .report import ReportBuilder
from .search import SearchResult, WebSearchTool
from .summarize import ResearchSynthesizer, SynthesisResult

logger = logging.getLogger(__name__)
ProgressCallback = Optional[Callable[[str, Dict[str, object]], None]]


@dataclass
class AgentConfig:
    topic: str
    model: str
    max_search_results: int = 8
    timeout: int = 15
    max_pages_to_read: int = 6


class ResearchAgent:
    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.search_tool = WebSearchTool(max_results=config.max_search_results)
        self.fetcher = PageFetcher(timeout=config.timeout)
        self.synthesizer = ResearchSynthesizer(model=config.model)

    def run(self, progress_callback: ProgressCallback = None) -> Tuple[str, List[str], List[SearchResult], List[PageContent]]:
        payload = self.run_detailed(progress_callback=progress_callback)
        return payload["report"], payload["queries"], payload["results"], payload["pages"]

    def run_detailed(self, progress_callback: ProgressCallback = None) -> Dict[str, object]:
        self._emit(progress_callback, "status", {"message": "Generating search queries..."})
        queries = self._generate_queries(self.config.topic)
        self._emit(progress_callback, "queries_generated", {"queries": queries})

        all_results: List[SearchResult] = []
        for index, query in enumerate(queries, start=1):
            self._emit(
                progress_callback,
                "searching",
                {"message": f"Searching for query {index}/{len(queries)}", "query": query},
            )
            try:
                found = self.search_tool.search(query)
                all_results.extend(found)
                logger.info("Query %r returned %d results", query, len(found))
                self._emit(
                    progress_callback,
                    "search_complete",
                    {"query": query, "count": len(found), "results": [asdict(r) for r in found[:3]]},
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Search failed for %r: %s", query, exc)
                self._emit(progress_callback, "warning", {"message": f"Search failed for '{query}': {exc}"})

        deduped_results = self._dedupe_results(all_results)
        selected_results = deduped_results[: self.config.max_pages_to_read]
        self._emit(
            progress_callback,
            "results_selected",
            {"count": len(selected_results), "results": [asdict(r) for r in selected_results]},
        )

        pages: List[PageContent] = []
        for index, result in enumerate(selected_results, start=1):
            self._emit(
                progress_callback,
                "fetching",
                {"message": f"Reading source {index}/{len(selected_results)}", "url": result.url, "title": result.title},
            )
            page = self.fetcher.fetch(result.url)
            if not page.title or page.title == "Untitled":
                page.title = result.title
            pages.append(page)
            self._emit(
                progress_callback,
                "fetched",
                {
                    "url": page.url,
                    "title": page.title,
                    "error": page.error,
                    "preview": page.text[:300],
                },
            )

        self._emit(progress_callback, "synthesizing", {"message": "Building structured synthesis..."})
        synthesis = self.synthesizer.synthesize(self.config.topic, pages)
        self._emit(
            progress_callback,
            "synthesis_complete",
            {
                "introduction": synthesis.introduction,
                "sections": synthesis.sections,
                "conclusion": synthesis.conclusion,
            },
        )

        report = ReportBuilder.build_markdown(
            topic=self.config.topic,
            search_queries=queries,
            search_results=selected_results,
            pages=pages,
            synthesis=synthesis,
        )
        self._emit(progress_callback, "done", {"message": "Research report is ready."})
        return {
            "topic": self.config.topic,
            "report": report,
            "queries": queries,
            "results": selected_results,
            "pages": pages,
            "synthesis": synthesis,
        }

    def _generate_queries(self, topic: str) -> List[str]:
        base = topic.strip()
        return [
            f"{base} overview",
            f"{base} benefits challenges",
            f"{base} latest research trends",
            f"{base} real world applications",
            f"{base} controversies limitations",
        ]

    @staticmethod
    def _dedupe_results(results: List[SearchResult]) -> List[SearchResult]:
        seen = set()
        unique: List[SearchResult] = []
        for item in results:
            url = item.url.split("#")[0]
            if url in seen:
                continue
            seen.add(url)
            unique.append(item)
        return unique

    @staticmethod
    def _emit(progress_callback: ProgressCallback, event: str, payload: Dict[str, object]) -> None:
        if progress_callback:
            progress_callback(event, payload)



def serialize_search_results(results: List[SearchResult]) -> List[Dict[str, str]]:
    return [asdict(item) for item in results]



def serialize_pages(pages: List[PageContent]) -> List[Dict[str, object]]:
    return [asdict(page) for page in pages]



def serialize_synthesis(synthesis: SynthesisResult) -> Dict[str, object]:
    return asdict(synthesis)



def load_config(topic: str) -> AgentConfig:
    return AgentConfig(
        topic=topic,
        model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        max_search_results=int(os.getenv("MAX_SEARCH_RESULTS", "8")),
        timeout=int(os.getenv("REQUEST_TIMEOUT", "15")),
        max_pages_to_read=int(os.getenv("MAX_PAGES_TO_READ", "6")),
    )
