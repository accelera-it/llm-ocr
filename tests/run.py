"""data/ dagi har rasmni API'ga yuboradi, javobni rasm yoniga <nom>.txt qilib yozadi.

Ishga tushirish: docker compose run --rm tests
"""
import sys
import time
from pathlib import Path

import httpx

API_URL = "http://api:8000"
DATA = Path(__file__).parent / "data"
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}


def main() -> int:
    images = sorted(p for p in DATA.iterdir() if p.suffix.lower() in IMAGES)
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
        output = image.with_suffix(".txt")
        output.write_text(response.json()["text"] + "\n", encoding="utf-8")
        print(f"OK   {image.name} -> {output.name}: {time.time() - start:.1f}s", flush=True)
    print(f"\nJami {len(images)}, xato {failed}")
    return 1 if failed or not images else 0


if __name__ == "__main__":
    sys.exit(main())
