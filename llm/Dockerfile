FROM vllm/vllm-openai-cpu:v0.35.0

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
 
EXPOSE 8000

ENTRYPOINT exec env \
    VLLM_CPU_KVCACHE_SPACE=1 \
    VLLM_CPU_OMP_THREADS_BIND=0-9 \
    vllm serve Qwen/Qwen3-VL-2B-Instruct \
    --host 0.0.0.0 \
    --port 8000 \
    --dtype bfloat16 \
    --max-model-len 8192 \
    --max-num-seqs 4 \
    --limit-mm-per-prompt '{"image": 1, "video": 0}' \
    --mm-processor-cache-gb 0 \
    --skip-mm-profiling
