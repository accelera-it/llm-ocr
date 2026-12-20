# llm-ocr

Rasmdagi matnni o'qib beradigan servis (OCR). Tillar: rus, ingliz, o'zbek (kirill, lotin, yangi lotin).

Model: [`Qwen/Qwen3-VL-2B-Instruct`](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct), [vLLM](https://github.com/vllm-project/vllm) orqali ishlaydi.

```
brauzer -> ui (Streamlit, :8081) -> api (FastAPI) -> llm (vLLM)
```

| Papka | Vazifasi |
|---|---|
| `llm/` | vLLM `Dockerfile` (CPU) |
| `api/` | `POST /ocr`: rasm kiradi, matn chiqadi |
| `ui/` | rasm yuklash sahifasi |
| `tests/` | har til uchun rasm (`data/`) va ularni API'ga yuboradigan skript |
| `docs/` | `run-metal.sh` (vLLM Mac GPU'sida), o'rnatish eslatmalari |

## Ishga tushirish

### Hammasi Docker'da (CPU)

```sh
docker compose up -d --build
```

Sahifa: http://localhost:8081

Birinchi marta model yuklanadi (4.3 GB), shu sabab sahifa kechroq ochiladi. Docker'ga kamida 16 GB RAM bering: `llm` ning o'zi 12 GB gacha oladi.

### Mac GPU bilan (tezroq)

Docker Mac GPU'sini ko'rmaydi, shuning uchun vLLM Mac'ning o'zida ishlaydi. Apple Silicon va macOS 15+ kerak.

```sh
brew tap vllm-project/vllm-metal https://github.com/vllm-project/vllm-metal
brew install vllm-project/vllm-metal/vllm-metal

./docs/run-metal.sh         # terminal band bo'lib turadi
```

Boshqa terminalda:

```sh
docker compose stop llm
VLLM_URL=http://host.docker.internal:8082/v1 docker compose up -d --build --no-deps api ui
```

Docker rejimiga qaytish: `docker compose up -d`

## Tezlik (M3 Max)

| Rasm | Docker (CPU) | Mac GPU |
|---|---|---|
| Kichik rasm | 9-17 s | 1-2.5 s |
| A4 sahifa, 25 qator | ~2 daqiqa | ~15 s |

## API

`POST /ocr`, `multipart/form-data`, maydon nomi `file` (rasm, 20 MB gacha):

```json
{"text": "...", "truncated": false}
```

`truncated: true` - matn juda uzun, oxiri kesilgan. `GET /health` - model tayyorligini ko'rsatadi.

API faqat `vllm_lan` tarmog'i ichida ochiq: `http://api:8000`. Tashqariga faqat UI chiqarilgan. Login yo'q, shuning uchun 8081 portni internetga ochmang.

## Testlar

```sh
docker compose run --rm --no-deps tests
```

`tests/data/` dagi har rasm API'ga yuboriladi, javob uning yoniga `<nom>.txt` bo'lib yoziladi. O'z rasmingizni ham `tests/data/` ga qo'yishingiz mumkin.

To'g'ri matn bilan avval solishtirilgan natijalar (belgilar bo'yicha xato):

| Yozuv | Xato |
|---|---|
| Rus, ingliz | 0% |
| O'zbek lotin | 0-0.7% |
| O'zbek kirill | 0.6-3.8% (`ҳ` ba'zan `х` bo'ladi) |
| Yangi o'zbek lotini | 3.4-3.5% (`õ` o'rniga `ö`) |
| Aralash | 3.9% |

## Sozlamalar

- `llm/Dockerfile`: model, kontekst (`--max-model-len`), KV cache, yadrolar (hammasi `ENTRYPOINT` ichida). `VLLM_CPU_OMP_THREADS_BIND=0-9` M3 Max uchun, boshqa kompyuterda tez yadrolar soniga moslang.
- `api/main.py`: prompt, `MAX_TOKENS`, `MAX_SIDE`. Modelni almashtirsangiz, `MODEL` ni shu yerda ham o'zgartiring.
- `ui/Dockerfile`: Streamlit.
