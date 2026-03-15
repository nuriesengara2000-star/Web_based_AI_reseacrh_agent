from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

from .fetch import PageContent
from .search import SearchResult
from .summarize import SynthesisResult


class ReportBuilder:
    @staticmethod
    def build_markdown(
        topic: str,
        search_queries: List[str],
        search_results: List[SearchResult],
        pages: List[PageContent],
        synthesis: SynthesisResult,
    ) -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines: List[str] = [
            f"# Research Report: {topic}",
            "",
            f"Generated at: {timestamp}",
            "",
            "## Introduction",
            synthesis.introduction,
            "",
        ]

        for section in synthesis.sections:
            lines.append(f"## {section.get('heading', 'Section')}")
            lines.append(section.get("content", ""))
            lines.append("")

        if synthesis.contradictions:
            lines.append("## Contradictions or Differing Views")
            for item in synthesis.contradictions:
                lines.append(f"- {item}")
            lines.append("")

        if synthesis.duplicate_themes:
            lines.append("## Duplicate Themes Removed During Synthesis")
            for item in synthesis.duplicate_themes:
                lines.append(f"- {item}")
            lines.append("")

        lines.extend([
            "## Conclusion",
            synthesis.conclusion,
            "",
            "## Search Queries Used",
        ])
        for query in search_queries:
            lines.append(f"- {query}")
        lines.append("")

        lines.append("## Sources")
        for page in ReportBuilder._unique_pages(pages):
            status = "(failed to parse)" if page.error else ""
            lines.append(f"- [{page.title}]({page.url}) {status}".rstrip())
        lines.append("")

        lines.append("## Search Result Trace")
        for result in search_results:
            lines.append(f"- **Query:** {result.query} | **Title:** {result.title} | **URL:** {result.url}")

        return "\n".join(lines).strip() + "\n"

    @staticmethod
    def _unique_pages(pages: Iterable[PageContent]) -> List[PageContent]:
        seen = set()
        unique: List[PageContent] = []
        for page in pages:
            if page.url in seen:
                continue
            seen.add(page.url)
            unique.append(page)
        return unique
