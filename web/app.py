from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from queue import Queue
from threading import Thread

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from src.agent import (
    ResearchAgent,
    load_config,
    serialize_pages,
    serialize_search_results,
    serialize_synthesis,
)

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Research Agent Web UI")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class ResearchRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=200)


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/research")
def run_research(payload: ResearchRequest) -> JSONResponse:
    config = load_config(payload.topic)
    agent = ResearchAgent(config)
    detailed = agent.run_detailed()
    return JSONResponse(
        {
            "topic": detailed["topic"],
            "queries": detailed["queries"],
            "results": serialize_search_results(detailed["results"]),
            "pages": serialize_pages(detailed["pages"]),
            "synthesis": serialize_synthesis(detailed["synthesis"]),
            "report": detailed["report"],
        }
    )


@app.get("/api/research/stream")
async def stream_research(topic: str) -> StreamingResponse:
    cleaned = topic.strip()
    if len(cleaned) < 3:
        raise HTTPException(status_code=400, detail="Topic must be at least 3 characters long.")

    queue: Queue[dict] = Queue()

    def worker() -> None:
        try:
            config = load_config(cleaned)
            agent = ResearchAgent(config)

            def progress(event: str, payload: dict) -> None:
                queue.put({"event": event, "data": payload})

            detailed = agent.run_detailed(progress_callback=progress)
            queue.put(
                {
                    "event": "final_result",
                    "data": {
                        "topic": detailed["topic"],
                        "queries": detailed["queries"],
                        "results": serialize_search_results(detailed["results"]),
                        "pages": serialize_pages(detailed["pages"]),
                        "synthesis": serialize_synthesis(detailed["synthesis"]),
                        "report": detailed["report"],
                    },
                }
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Streaming research failed")
            queue.put({"event": "error", "data": {"message": str(exc)}})
        finally:
            queue.put({"event": "end", "data": {}})

    Thread(target=worker, daemon=True).start()

    async def event_stream():
        while True:
            item = await asyncio.to_thread(queue.get)
            event = item["event"]
            data = json.dumps(item["data"], ensure_ascii=False)
            yield f"event: {event}\ndata: {data}\n\n"
            if event == "end":
                break

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/api/export-markdown")
def export_markdown(payload: ResearchRequest) -> JSONResponse:
    config = load_config(payload.topic)
    agent = ResearchAgent(config)
    detailed = agent.run_detailed()
    filename = f"{payload.topic.lower().replace(' ', '_')[:40]}_report.md"
    output_path = BASE_DIR / filename
    output_path.write_text(detailed["report"], encoding="utf-8")
    return JSONResponse({"download_url": f"/download/{filename}"})


@app.get("/download/{filename}")
def download_file(filename: str) -> FileResponse:
    path = BASE_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, filename=filename, media_type="text/markdown")
