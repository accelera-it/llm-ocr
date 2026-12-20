import base64
import io
import os

import httpx
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, ImageOps

VLLM_URL = os.getenv("VLLM_URL", "http://host.docker.internal:8082/v1").rstrip("/")
MODEL = os.getenv("MODEL", "Qwen/Qwen3-VL-2B-Instruct")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))
MAX_SIDE = int(os.getenv("MAX_SIDE", "1600"))
MAX_BYTES = 20 * 1024 * 1024

# Bu yerda tillarni sanab o'tmang: sinovda bu yangi o'zbek lotinida xatoni ~3% dan
# 12-40% ga oshirdi (model harflarni boshqa yozuvga o'girib yuboradi).
PROMPT = (
    "Extract all text from this image exactly as written, in its original "
    "language and reading order. Keep line breaks. Copy letters with marks such "
    "as õ, ŏ, ğ, ş, ç, ў, қ, ғ, ҳ exactly as printed. Do not translate, explain "
    "or add anything. Return only the text."
)

app = FastAPI(title="OCR API")
client = httpx.Client(base_url=VLLM_URL, timeout=httpx.Timeout(900, connect=5))


def to_data_url(raw: bytes) -> str:
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
        # Shaffof fon qora bo'lib qolmasligi uchun oq fonga qo'yamiz.
        rgba = image.convert("RGBA")
        image = Image.new("RGB", rgba.size, "white")
        image.paste(rgba, mask=rgba.getchannel("A"))
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise HTTPException(400, "Fayl rasm emas yoki buzilgan") from e
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@app.get("/health")
def health():
    try:
        models = [m["id"] for m in client.get("/models").raise_for_status().json()["data"]]
    except httpx.HTTPError as e:
        raise HTTPException(503, f"vLLM javob bermayapti: {VLLM_URL}") from e
    if MODEL not in models:
        raise HTTPException(503, f"vLLM'da {MODEL} yo'q, bor modellar: {models}")
    return {"status": "ok", "model": MODEL}


@app.post("/ocr")
def ocr(file: UploadFile = File(...)):
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Rasm 20 MB dan katta")

    payload = {
        "model": MODEL,
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": to_data_url(raw)}},
                    {"type": "text", "text": PROMPT},
                ],
            }
        ],
    }
    try:
        response = client.post("/chat/completions", json=payload)
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"vLLM xatosi: {e.response.text[:500]}") from e
    except httpx.HTTPError as e:
        raise HTTPException(503, f"vLLM javob bermayapti: {VLLM_URL}") from e

    choice = response.json()["choices"][0]
    return {
        "text": (choice["message"]["content"] or "").strip(),
        "truncated": choice["finish_reason"] == "length",
    }
