# CPU versiya: Mac'da Docker Metal GPU'ni ko'rmaydi.
# NVIDIA serverda: FROM vllm/vllm-openai:v0.35.0 va compose'da GPU ruxsati.
FROM vllm/vllm-openai-cpu:v0.35.0

# ARM CPU'da bfloat16 SDPA float32'dan ~245 marta sekin (4568 ms / 18.6 ms), rasm
# encoder'i qotib qoladi. Faqat shu amalni float32'da hisoblaymiz.
RUN python3 - <<'PY'
import importlib.util, pathlib
root = pathlib.Path(importlib.util.find_spec("vllm").submodule_search_locations[0])
f = root / "v1/attention/ops/vit_attn_wrappers.py"
s = f.read_text()
old = '''        output = F.scaled_dot_product_attention(
            q, k, v, dropout_p=0.0, scale=scale, enable_gqa=enable_gqa
        )
'''
new = '''        output = F.scaled_dot_product_attention(
            q.float(), k.float(), v.float(),
            dropout_p=0.0, scale=scale, enable_gqa=enable_gqa,
        ).to(q.dtype)
'''
assert s.count(old) == 1, "vLLM versiyasi o'zgargan, tuzatishni tekshiring"
f.write_text(s.replace(old, new))
PY

# Sozlamalar
# VLLM_CPU_OMP_THREADS_BIND: M3 Max'dagi 10 ta tez yadro. Hammasini bersak, sekin
# yadrolar kuttiradi: 13 yadro ~4 token/s, 10 yadro ~14 token/s.
# VLLM_CPU_KVCACHE_SPACE: KV cache uchun RAM (GB), 1 GB ~ 9300 token.
# Oshirsangiz docker-compose.yml dagi mem_limit ni ham oshiring.
ENV MODEL=Qwen/Qwen3-VL-2B-Instruct \
    DTYPE=bfloat16 \
    MAX_MODEL_LEN=8192 \
    MAX_NUM_SEQS=4 \
    LIMIT_MM_PER_PROMPT='{"image": 1, "video": 0}' \
    VLLM_CPU_KVCACHE_SPACE=1 \
    VLLM_CPU_OMP_THREADS_BIND=0-9

EXPOSE 8000

ENTRYPOINT exec vllm serve "$MODEL" \
    --host 0.0.0.0 \
    --port 8000 \
    --dtype "$DTYPE" \
    --max-model-len "$MAX_MODEL_LEN" \
    --max-num-seqs "$MAX_NUM_SEQS" \
    --limit-mm-per-prompt "$LIMIT_MM_PER_PROMPT" \
    --mm-processor-cache-gb 0 \
    --skip-mm-profiling
