"""Models already on this server: the HuggingFace cache and the folders in config `model_dirs`.

For each model it reads config.json (architecture, quantization, dtype, context) so the panel can tell variants of
the base model (same architecture: fine-tunes, AWQ/GPTQ/FP8 builds) from other families, and GGUF files, which go to
llama.cpp. Nothing is downloaded or changed here.
"""
import json
import os
import re
import time
from pathlib import Path

_cache = {"at": 0, "key": None, "items": []}
GGUF_SHARD = re.compile(r"^(.*)-(\d{5})-of-(\d{5})\.gguf$", re.IGNORECASE)


def hf_hub():
    if os.environ.get("HF_HUB_CACHE"):
        return Path(os.environ["HF_HUB_CACHE"]).expanduser()
    return Path(os.environ.get("HF_HOME", "~/.cache/huggingface")).expanduser() / "hub"


def _size(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.stat(os.path.join(root, f)).st_size  # follows HF snapshot symlinks to the blobs
            except OSError:
                pass
    return total


def read_config(folder):
    try:
        cfg = json.loads((Path(folder) / "config.json").read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(cfg, dict):
        return None
    text = cfg.get("text_config")
    if not isinstance(text, dict):
        text = {}
    quant = cfg.get("quantization_config") or text.get("quantization_config") or {}
    if not isinstance(quant, dict):
        quant = {}
    method = quant.get("quant_method") or quant.get("format") or ""
    if not method and re.search(r"(fp8|awq|gptq|int4|int8)", str(folder).lower()):
        method = re.search(r"(fp8|awq|gptq|int4|int8)", str(folder).lower()).group(1)
    return {
        "architectures": cfg.get("architectures") or [],
        "model_type": cfg.get("model_type") or text.get("model_type") or "",
        "quant": method,
        "dtype": cfg.get("torch_dtype") or text.get("torch_dtype") or "",
        "context": cfg.get("max_position_embeddings") or text.get("max_position_embeddings"),
    }


def scan(model_dirs, ttl=60):
    key = (str(hf_hub()), tuple(str(d) for d in model_dirs))
    if _cache["key"] == key and time.time() - _cache["at"] < ttl:
        return _cache["items"]
    items = []
    hub = hf_hub()
    if hub.is_dir():
        for d in sorted(hub.glob("models--*")):
            snaps = sorted((d / "snapshots").glob("*"), key=lambda p: p.stat().st_mtime, reverse=True) \
                if (d / "snapshots").is_dir() else []
            if not snaps:
                continue
            repo_id = d.name[len("models--"):].replace("--", "/", 1)
            info = read_config(snaps[0])
            ggufs = sorted(snaps[0].glob("*.gguf"))
            if info:
                items.append({"id": repo_id, "value": repo_id, "where": "HuggingFace 캐시", "kind": "hf",
                              "size": _size(d / "blobs"), **info})
            items.extend(_ggufs(ggufs, repo_id + "/", "HuggingFace 캐시"))
    for base in model_dirs:
        base = Path(str(base)).expanduser()
        if not base.is_dir():
            continue
        for d in sorted(p for p in base.iterdir() if p.is_dir()):
            info = read_config(d)
            if info:
                items.append({"id": d.name, "value": str(d), "where": str(base), "kind": "hf", "size": _size(d),
                              **info})
            items.extend(_ggufs(sorted(d.glob("*.gguf")), d.name + "/", str(base)))
        items.extend(_ggufs(sorted(base.glob("*.gguf")), "", str(base)))
    _cache.update(at=time.time(), key=key, items=items)
    return items


def _ggufs(paths, prefix, where):
    sizes = {}
    for path in paths:
        try:
            if path.is_file() and (size := path.stat().st_size) > 0:
                sizes[path.name] = size
        except OSError:
            continue
    for path in paths:
        size = sizes.get(path.name)
        if size is None:
            continue
        shard = GGUF_SHARD.fullmatch(path.name)
        if shard:
            stem, index, count = shard.groups()
            if index != "00001" or int(count) == 0:
                continue
            parts = [sizes.get(f"{stem}-{i:05d}-of-{count}{path.suffix}") for i in range(1, int(count) + 1)]
            if None in parts:
                continue
            size = sum(parts)
        m = re.search(r"(I?Q\d[_A-Z0-9]*|F16|BF16|F32)", path.name, re.I)
        # Keep the snapshot filename. llama.cpp locates the other shards beside it.
        yield {"id": prefix + path.name, "value": str(path.absolute()), "where": where, "kind": "gguf", "size": size,
               "architectures": [], "model_type": "gguf", "quant": m.group(1).upper() if m else "gguf", "dtype": "",
               "context": None}


def served_name(model_id):
    name = Path(str(model_id).rstrip("/")).name
    name = re.sub(r"\.gguf$", "", name, flags=re.I)
    return re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-") or "model"
