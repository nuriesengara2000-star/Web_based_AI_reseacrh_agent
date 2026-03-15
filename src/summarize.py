from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, List

from openai import OpenAI

from .fetch import PageContent


@dataclass
class SynthesisResult:
    introduction: str
    sections: List[Dict[str, str]]
    conclusion: str
    contradictions: List[str]
    duplicate_themes: List[str]


class ResearchSynthesizer:
    def __init__(self, model: str) -> None:
        self.client = OpenAI()
        self.model = model

    def synthesize(self, topic: str, pages: List[PageContent]) -> SynthesisResult:
        usable_pages = [p for p in pages if p.text and not p.error]
        if not usable_pages:
            raise ValueError("No usable pages were available for synthesis.")

        compiled_sources = []
        for idx, page in enumerate(usable_pages, start=1):
            compiled_sources.append(
                f"SOURCE {idx}\n"
                f"TITLE: {page.title}\n"
                f"URL: {page.url}\n"
                f"TEXT:\n{page.text}\n"
            )

        prompt = f"""
You are a research synthesis assistant.

Task:
Create a concise but well-structured research report for the topic: {topic!r}.
You must:
1. Merge overlapping ideas.
2. Remove repeated information.
3. Highlight contradictions or disagreements if they exist.
4. Return valid JSON only.
5. Avoid making up facts that are not in the sources.

Return JSON with this schema:
{{
  "introduction": "...",
  "sections": [
    {{"heading": "...", "content": "..."}}
  ],
  "conclusion": "...",
  "contradictions": ["..."],
  "duplicate_themes": ["..."]
}}

Sources:
{chr(10).join(compiled_sources)}
"""

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
        )
        text = response.output_text.strip()
        data = json.loads(text)

        return SynthesisResult(
            introduction=data.get("introduction", ""),
            sections=data.get("sections", []),
            conclusion=data.get("conclusion", ""),
            contradictions=data.get("contradictions", []),
            duplicate_themes=data.get("duplicate_themes", []),
        )
