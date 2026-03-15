from __future__ import annotations

import argparse
import logging
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console

from src.agent import ResearchAgent, load_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Autonomous research agent")
    parser.add_argument("topic", help="Research topic, for example: 'Quantum computing'")
    parser.add_argument(
        "--output",
        default="report.md",
        help="Path to the output Markdown report",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    console.print(f"[bold cyan]Research topic:[/bold cyan] {args.topic}")
    console.print("[bold cyan]Running agent...[/bold cyan]")

    config = load_config(args.topic)
    agent = ResearchAgent(config)

    def progress(event: str, payload: dict) -> None:
        if event in {"status", "searching", "fetching", "synthesizing", "done", "warning"}:
            console.print(f"[yellow]{payload.get('message', event)}[/yellow]")

    report, queries, results, pages = agent.run(progress_callback=progress)

    output_path = Path(args.output)
    output_path.write_text(report, encoding="utf-8")

    console.print(f"[green]Done.[/green] Report saved to {output_path}")
    console.print(f"Queries used: {len(queries)} | Search results kept: {len(results)} | Pages fetched: {len(pages)}")


if __name__ == "__main__":
    main()
