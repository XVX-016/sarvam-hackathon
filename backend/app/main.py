from fastapi import FastAPI

app = FastAPI(title="Unstuck", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok", "service": "unstuck"}
