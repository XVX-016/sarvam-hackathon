from .workflow import APP as app


@app.get("/health")
def health():
    return {"status": "ok", "service": "unstuck"}
