#!/bin/sh
# vLLM'ni Mac GPU'sida (Metal) ishga tushiradi. Docker Metal'ni ko'rmaydi,
# shuning uchun bu konteynerda emas, Mac'ning o'zida ishlaydi.
# VLLM_METAL_BACKEND=mps Qwen3-VL'ni qo'llamaydi, shu sabab olib tashlanadi.
exec env -u VLLM_METAL_BACKEND vllm serve Qwen/Qwen3-VL-2B-Instruct \
    --host 127.0.0.1 \
    --port 8082 \
    --max-model-len 8192 \
    --gpu-memory-utilization 0.3
