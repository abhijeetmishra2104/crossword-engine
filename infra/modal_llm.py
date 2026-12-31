"""One open-weights instruct model behind an OpenAI-compatible URL, on Modal.

    modal run infra/modal_llm.py::download     # once, CPU only: fill the weights volume
    modal deploy infra/modal_llm.py            # prints the URL; costs nothing while idle

The scaling numbers below are the project's cost guard. tests/infra/test_modal_file.py checks them.
"""

import json
import os
import subprocess

import modal

# Gemma 4 26B-A4B, 4-bit: Apache 2.0, not gated, no Hugging Face token needed. It is a
# mixture-of-experts model: 26B parameters of knowledge, about 4B active per token, so it is
# quick on a small GPU. The 17 GB of weights fit a 24 GB card with room for the KV cache.
MODEL = "cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit"
REVISION = "5c5db8a7aeabb70b27923ef56536aa5343ecbb5b"
SERVED_NAME = "crossword-llm"

# The first choice was the cheaper "L4", but on 2026-12-31 Modal had none free for over an hour, so
# the owner approved this one. Both have 24 GB. No other GPU is allowed in this project.
GPU = "A10G"

PORT = 8000
MINUTES = 60
CACHE = "/root/.cache/huggingface"

app = modal.App("crossword-llm")

volume = modal.Volume.from_name("crossword-llm-cache", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("vllm==0.35.0")
    .env(
        {
            "HF_HOME": CACHE,
            # Fast downloads. This replaced hf_transfer in huggingface_hub 1.x.
            "HF_XET_HIGH_PERFORMANCE": "1",
            # Keep compiled kernels beside the weights so later cold starts are shorter.
            "VLLM_CACHE_ROOT": f"{CACHE}/vllm",
        }
    )
)


@app.function(image=image, volumes={CACHE: volume}, cpu=4, memory=8192, timeout=60 * MINUTES)
def download() -> None:
    """Fill the volume on a CPU machine, so no GPU minute is spent downloading."""
    from huggingface_hub import snapshot_download

    path = snapshot_download(MODEL, revision=REVISION)
    volume.commit()
    print(f"{MODEL}@{REVISION} is in {path}")


@app.function(
    image=image,
    gpu=GPU,
    cpu=4,
    memory=16384,
    volumes={CACHE: volume},
    secrets=[modal.Secret.from_name("crossword-llm")],
    min_containers=0,
    max_containers=1,
    scaledown_window=180,
    timeout=3600,
)
@modal.concurrent(max_inputs=32)
@modal.web_server(PORT, startup_timeout=15 * MINUTES)
def serve() -> None:
    command = [
        "vllm", "serve", MODEL,
        "--revision", REVISION,
        "--served-model-name", SERVED_NAME,
        "--host", "0.0.0.0",
        "--port", str(PORT),
        "--max-model-len", "8192",
        "--max-num-seqs", "32",
        "--gpu-memory-utilization", "0.92",
        "--api-key", os.environ["VLLM_API_KEY"],
        "--seed", "0",
        # Text only: skip the image encoder and its memory.
        "--language-model-only",
        # Plain answers, never reasoning output.
        "--default-chat-template-kwargs", json.dumps({"enable_thinking": False}),
    ]  # fmt: skip
    subprocess.Popen(command, env={**os.environ, "HF_HUB_OFFLINE": "1"})
