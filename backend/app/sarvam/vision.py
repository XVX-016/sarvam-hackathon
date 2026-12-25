import os, hashlib, json, time
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
_client = None
CACHE_DIR = Path(__file__).resolve().parents[2] / "cache" / "vision"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def client():
    global _client
    if _client is None:
        _client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
    return _client


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_document(path, language="en-IN", output_format="md"):
    h = file_hash(path)
    cache_file = CACHE_DIR / (h + ".json")
    if cache_file.exists():
        return json.loads(cache_file.read_text())["text"]

    with open(path, "rb") as f:
        job = client().doc_ai.parse(file=f, language=language, output_format=output_format)
    for _ in range(60):
        st = client().doc_ai.get_status(job.job_id)
        if st.status in ("completed", "partially_completed", "failed", "rejected"):
            break
        time.sleep(2)
    if st.status not in ("completed", "partially_completed"):
        raise RuntimeError(f"Vision failed: {st.status}")
    res = client().doc_ai.get_results(job.job_id)
    # extract text from pages
    texts = []
    for doc in res.documents:
        for page in doc.pages:
            # page may have markdown/html
            md = getattr(page, "markdown", None) or getattr(page, "text", None)
            if md:
                texts.append(md)
    text = "\n\n".join(texts)
    cache_file.write_text(json.dumps({"text": text}))
    return text
