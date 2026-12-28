"""Start and stop rented GPU endpoints. The API key comes from RUNPOD_API_KEY and is never stored here."""
import json
import os
import time
import urllib.error
import urllib.request

API = "https://api.runpod.io/v2"
IMAGE = "runpod/worker-v1-vllm:v2.33.1"   # vLLM 0.35.0
PREFIX = "scam-eval-"                      # only endpoints with this name are ever touched
KEY = os.environ.get("RUNPOD_API_KEY", "")

MODELS = {
    "gpt-oss": {"repo": "openai/gpt-oss-120b", "env": {"REASONING_PARSER": "openai_gptoss"}, "attempt": 2},
    "glimmer": {"repo": "meta-models/Muse-Glimmer-30B", "env": {"REASONING_PARSER": "muse_glimmer"}},
    "judge": {"repo": "Qwen/Qwen3.8-27B-FP8", "env": {"REASONING_PARSER": "qwen3", "MAX_CONCURRENCY": "32",
                                                      "VLLM_EXTRA_ARGS": "--language-model-only"},
              "pool": "ADA_48_PRO", "attempt": 6},   # smaller model, so a cheaper GPU does
}


PRICE = {"AMPERE_80": 2.99, "ADA_48_PRO": 1.89}   # dollars an hour, checked Dec 26 2026


def hourly(name):
    return PRICE[MODELS[name].get("pool", "AMPERE_80")]


def call(method, path, body=None, base=API):
    req = urllib.request.Request(base + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read().decode()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path}: {e.code} {e.read().decode()[:400]}") from None
    return json.loads(text) if text else None


def balance():
    return call("GET", "/billing/balance")["balanceAmount"]


def label(name):
    # RunPod won't reuse the name of a deleted endpoint, so a new attempt needs a new number.
    return f"{PREFIX}{name}-{MODELS[name].get('attempt', 1)}"


def endpoint_body(name):
    m = MODELS[name]
    return {
        "name": label(name), "image": IMAGE, "type": "QUEUE", "disk": 250,
        "gpu": {"pools": [m.get("pool", "AMPERE_80")], "count": 1, "minCudaVersion": "13.0"},
        # One worker at most, so nothing can scale up and burn money. It shuts off 2 minutes after the last job.
        "workers": {"min": 0, "max": 1, "idleTimeout": 120, "initTimeout": 2400},
        "scaling": {"type": "QUEUE_DELAY", "queueDelay": 4}, "timeout": 900000,
        "env": {"MODEL_NAME": m["repo"], "MAX_MODEL_LEN": "16384", "GPU_MEMORY_UTILIZATION": "0.92",
                "MAX_CONCURRENCY": "64", **m["env"]},
    }


def ours():
    found = call("GET", "/serverless")
    rows = found if isinstance(found, list) else next(v for v in found.values() if isinstance(v, list))
    return {r["name"].split(" ")[0]: r["id"] for r in rows if r["name"].startswith(PREFIX)}


def start(name):
    """Create the endpoint, or reuse it if it's already there. Returns the base URL."""
    ident = ours().get(label(name)) or call("POST", "/serverless", endpoint_body(name))["id"]
    return f"https://api.runpod.ai/v2/{ident}/openai/v1"


def stop_all():
    """Delete every endpoint we made. Returns whatever is still there afterwards."""
    for ident in ours().values():
        call("DELETE", f"/serverless/{ident}")
    return ours()


def wait_ready(url, name, minutes=9):
    """Ask for one word until the model answers. Returns False if it isn't up in time."""
    end = time.time() + minutes * 60
    while time.time() < end:
        try:
            call("POST", "/chat/completions", {"model": MODELS[name]["repo"], "max_tokens": 5,
                 "messages": [{"role": "user", "content": "Say hi"}]}, base=url)
            return True
        except (RuntimeError, OSError) as e:
            last = e
            time.sleep(10)
    print(f"not ready: {last}")
    return False
