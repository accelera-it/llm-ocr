"""images/ dagi har rasmni API'ga yuboradi, javobni yoniga <nom>.txt qilib yozadi.

Ishga tushirish: docker compose run --rm tests
GPU bilan: docker compose -f docker-compose.gpu.yml run --rm tests
expected/<nom>.txt bo'lsa, natija u bilan solishtiriladi, bo'lmasa faqat yoziladi.
"""
import re
import sys
import time
from pathlib import Path

import httpx

API_URL = "http://api:8000"
MAX_ERROR = 3.0  # ruxsat etilgan xato, % (belgilar bo'yicha)
ROOT = Path(__file__).parent
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}


def normalize(text: str) -> str:
    # Apostrof turlari va bo'shliqlar xato hisoblanmaydi.
    return re.sub(r"\s+", " ", re.sub("[ʻʼ’‘`]", "'", text)).strip()


def error_rate(got: str, want: str) -> float:
    """Belgilar bo'yicha xato foizi (Levenshtein masofasi)."""
    got, want = normalize(got), normalize(want)
    row = list(range(len(want) + 1))
    for i, a in enumerate(got, 1):
        new = [i]
        for j, b in enumerate(want, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (a != b)))
        row = new
    return 100 * row[-1] / max(len(want), 1)


def main() -> int:
    images = sorted(p for p in (ROOT / "images").iterdir() if p.suffix.lower() in IMAGES)
    failed = 0
    for image in images:
        start = time.time()
        try:
            response = httpx.post(
                f"{API_URL}/ocr",
                files={"file": (image.name, image.read_bytes())},
                timeout=900,
            )
            response.raise_for_status()
        except httpx.HTTPError as e:
            failed += 1
            print(f"XATO {image.name}: {e}", flush=True)
            continue
        text = response.json()["text"]
        image.with_suffix(".txt").write_text(text + "\n", encoding="utf-8")

        seconds = time.time() - start
        expected = ROOT / "expected" / f"{image.stem}.txt"
        if not expected.exists():
            print(f"YOZILDI {image.name}: {seconds:.1f}s", flush=True)
            continue
        error = error_rate(text, expected.read_text(encoding="utf-8"))
        ok = error <= MAX_ERROR
        failed += not ok
        print(f"{'OK  ' if ok else 'XATO'} {image.name}: xato {error:.1f}%, {seconds:.1f}s", flush=True)
    print(f"\nJami {len(images)}, o'tmadi {failed}")
    return 1 if failed or not images else 0


if __name__ == "__main__":
    sys.exit(main())
