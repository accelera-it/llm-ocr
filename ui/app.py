import os

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://api:8000").rstrip("/")


def run_ocr(file) -> dict:
    """API'ga yuboradi; {"text", "truncated"} yoki {"error"} qaytaradi."""
    try:
        response = httpx.post(
            f"{API_URL}/ocr",
            files={"file": (file.name, file.getvalue(), file.type)},
            timeout=httpx.Timeout(910, connect=5),
        )
    except httpx.HTTPError as e:
        return {"error": f"API'ga ulanib bo'lmadi ({API_URL}): {e}"}
    if response.is_success:
        return response.json()
    try:
        return {"error": response.json()["detail"]}
    except (ValueError, KeyError):
        return {"error": f"API xatosi: HTTP {response.status_code}"}


st.set_page_config(page_title="OCR", page_icon="📄", layout="wide")
st.title("📄 OCR")

files = st.file_uploader(
    "Rasm yuklang",
    type=["png", "jpg", "jpeg", "webp", "bmp", "tiff"],
    accept_multiple_files=True,
)

# Natijalar sessiyada turadi: yuklab olish tugmasi sahifani qayta ishga tushiradi.
results = st.session_state.setdefault("results", {})

if st.button("Matnni o'qish", type="primary", disabled=not files):
    for file in files:
        with st.spinner(f"{file.name} o'qilmoqda..."):
            results[file.file_id] = run_ocr(file)

for file in files:
    result = results.get(file.file_id)
    st.subheader(file.name)
    left, right = st.columns(2)
    left.image(file.getvalue())
    if result is None:
        continue
    if "error" in result:
        right.error(result["error"])
        continue
    if result["truncated"]:
        right.warning("Matn juda uzun, oxiri kesilgan.")
    right.text_area("Matn", result["text"], height=400, key=f"text-{file.file_id}")
    right.download_button(
        "Yuklab olish (.txt)",
        result["text"],
        file_name=f"{file.name}.txt",
        key=f"download-{file.file_id}",
    )
