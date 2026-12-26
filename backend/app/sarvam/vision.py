import os, hashlib, json, time, mimetypes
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
    cache_file = CACHE_DIR / (h + "-blocks.json")
    if cache_file.exists():
        return json.loads(cache_file.read_text())["text"]

    with open(path, "rb") as f:
        mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
        job = client().doc_ai.parse(file=[(Path(path).name, f, mime)], language=language, output_format=output_format)
    for _ in range(60):
        st = client().doc_ai.get_status(job_id=job.job_id)
        if st.status in ("completed", "partially_completed", "failed", "rejected"):
            break
        time.sleep(2)
    if st.status not in ("completed", "partially_completed"):
        raise RuntimeError(f"Vision failed: {st.status}")
    res = client().doc_ai.get_results(job_id=job.job_id)
    # extract text from pages
    texts = []
    for doc in res.documents:
        for page in doc.pages:
            block_text = "\n".join(block.text for block in page.blocks if block.text)
            if block_text:
                texts.append(f"[Page {page.page_num}]\n{block_text}")
    text = "\n\n".join(texts)
    if not text:
        raise RuntimeError("Vision found no readable text")
    cache_file.write_text(json.dumps({"text": text}))
    return text
