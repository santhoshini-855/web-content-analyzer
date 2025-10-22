from processors.content_processor import get_structured_quotes

@app.get("/extract")
def extract_quotes():
    quotes = get_structured_quotes()
    if not quotes:
        return JSONResponse(
            content={"error": "Quotes not found. Please run scraper first."}, status_code=404
        )
    return {"quotes": quotes}
