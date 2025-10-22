import sys
from pathlib import Path
from typing import Any, Dict, AsyncGenerator
import logging
import traceback
import asyncio

from fastapi import FastAPI, Request, Query
from fastapi.responses import JSONResponse, StreamingResponse

# Ensure backend/src is importable
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from utils.url_utils import validate_url
from processors.content_extraction import analyze_url

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="Web Content Analyzer: Extraction + Analysis")

# --------------------
# Global Exception Handler
# --------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    tb = traceback.format_exc()
    logger.error("Unhandled exception during request %s %s:\n%s", request.method, request.url, tb)
    return JSONResponse(
        content={"error": "internal_server_error", "message": str(exc)},
        status_code=500,
    )

# --------------------
# POST /analyze
# --------------------
@app.post("/analyze")
async def analyze(request: Request) -> Dict[str, Any]:
    """Analyze a given URL: fetch content, extract quotes, and analyze text."""
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    url = payload.get("url") if isinstance(payload, dict) else None
    if not url or not isinstance(url, str):
        return JSONResponse(
            content={"error": "missing_url", "message": "Please provide a 'url' in JSON body."},
            status_code=400,
        )

    # Validate URL
    if not validate_url(url):
        return JSONResponse(
            content={"error": "invalid_url", "message": "URL is not allowed."},
            status_code=400,
        )

    try:
        result = await asyncio.to_thread(analyze_url, url)
    except Exception as e:
        logger.exception("analyze_url failed for %s: %s", url, str(e))
        return JSONResponse(
            content={"error": "analysis_failed", "message": str(e)},
            status_code=502,
        )

    if not isinstance(result, dict):
        return JSONResponse(
            content={"error": "bad_response", "message": "Analyzer returned unexpected response."},
            status_code=502,
        )

    # Include source URL in metadata
    result.setdefault("metadata", {})
    result["metadata"]["source_url"] = url
    result["status"] = "success"
    result["message"] = ""

    return JSONResponse(content=result)

# --------------------
# GET /analyze_stream (SSE for real-time progress)
# --------------------
@app.get("/analyze_stream")
async def analyze_stream(url: str = Query(...)) -> StreamingResponse:
    """Stream analysis progress using Server-Sent Events (SSE)"""
    if not validate_url(url):
        return JSONResponse(
            content={"error": "invalid_url", "message": "URL is not allowed."},
            status_code=400,
        )

    async def event_generator() -> AsyncGenerator[str, None]:
        yield f"data: Starting analysis for {url}\n\n"
        await asyncio.sleep(0.5)
        yield "data: Fetching page content...\n\n"

        try:
            text = await asyncio.to_thread(lambda: analyze_url(url))
        except Exception as e:
            yield f"data: Error: {str(e)}\n\n"
            return

        await asyncio.sleep(0.5)
        yield "data: Extracting quotes and analyzing content...\n\n"
        await asyncio.sleep(1)

        result = text
        result.setdefault("metadata", {})
        result["metadata"]["source_url"] = url
        result["status"] = "success"
        result["message"] = ""

        yield f"data: Analysis complete. Results ready.\n\n"
        yield f"data: {result}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
