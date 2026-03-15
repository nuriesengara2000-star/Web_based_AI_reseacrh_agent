# Research Agent

A lightweight AI research agent that searches the web, reads multiple sources, removes repetition, highlights differing views, and produces a structured Markdown report.

## Features

- Generates 3-5 search queries from one user topic
- Searches the web with DuckDuckGo via `ddgs`
- Extracts readable article text with `trafilatura` and `BeautifulSoup`
- Synthesizes a clean research summary with OpenAI
- Produces a Markdown report with source links
- Includes both:
  - **CLI mode** for fast testing
  - **Web mode** with frontend + backend + live pipeline updates

## Project Structure

```text
research_agent/
├── main.py
├── requirements.txt
├── .env.example
├── example_report.md
├── src/
│   ├── agent.py
│   ├── search.py
│   ├── fetch.py
│   ├── summarize.py
│   └── report.py
└── web/
    ├── app.py
    ├── templates/
    │   └── index.html
    └── static/
        ├── styles.css
        └── app.js
```

## Setup

Create and activate a virtual environment:

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file based on `.env.example`.

Example:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5-mini
MAX_SEARCH_RESULTS=8
MAX_PAGES_TO_READ=6
REQUEST_TIMEOUT=15
```

## Run the CLI Version

```bash
python main.py "Quantum computing" --output report.md
```

## Run the Web App

```bash
uvicorn web.app:app --reload
```

Then open:

```text
http://127.0.0.1:8000
```

## How the Web Version Works

1. User types a topic in the frontend
2. Frontend sends the topic to the FastAPI backend
3. Backend generates queries, runs search, fetches pages, and synthesizes output
4. Progress is streamed back to the browser with Server-Sent Events
5. Frontend updates the timeline, source cards, structured summary, and Markdown report live

## Submission Notes

This project matches the assignment requirements by including:

- autonomous search with multiple queries
- page reading and extraction
- repetition reduction and contradiction tracking
- structured report generation
- error handling during search and fetch
- a demo-friendly interface for presentation

## Demo Ideas

For submission/demo screenshots, show:

1. Topic input screen
2. Live pipeline while research is running
3. Final report with sections and sources
4. Downloaded Markdown file

## Possible Improvements

- add source ranking / credibility scoring
- save past runs in a database
- export to PDF or DOCX
- add citation markers inside summary sections
- add background jobs for longer research tasks
