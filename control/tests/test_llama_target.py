import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from llmctl import instances, scripts, settings


@pytest.mark.parametrize("layers,threads", [("0", "8"), ("all", "0")])
def test_llama_target_preserves_gpu_default_and_supports_cpu(tmp_path, layers, threads):
    target = "qwen3-coder-2080ti/run-llama-server.sh"
    script = scripts.discover(settings.DEFAULT_SCRIPTS)[target]
    model = tmp_path / "test.gguf"
    model.write_bytes(b"GGUF")

    launcher = tmp_path / "llama-server"
    launcher.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "print(json.dumps({'args': sys.argv[1:], 'devices': os.environ['CUDA_VISIBLE_DEVICES']}))\n"
    )
    launcher.chmod(0o755)

    gpu_probe = tmp_path / "nvidia-smi"
    gpu_probe.write_text('#!/bin/sh\nprintf "GPU 0\\nGPU 1\\n"\ntouch "$PROBE_MARKER"\n')
    gpu_probe.chmod(0o755)
    ss = tmp_path / "ss"
    ss.write_text("#!/bin/sh\nexit 0\n")
    ss.chmod(0o755)

    env = {
        "ENV_FILE": str(tmp_path / "no-env"),
        "LLAMA_SERVER": str(launcher),
        "MODEL_PATH": str(model),
        "LLAMA_PID_FILE": str(tmp_path / "test.pid"),
        "CUDA_VISIBLE_DEVICES": "0,1",
        "LLAMA_THREADS": threads,
    }
    if layers == "0":
        env["LLAMA_N_GPU_LAYERS"] = layers
    runtime = instances.Instance("test", target, env)
    assert instances.effective(runtime, script)["gpus"] == ([] if layers == "0" else ["0", "1"])

    marker = tmp_path / "gpu-probed"
    result = subprocess.run(
        ["bash", str(settings.REPO / target)],
        env={**env, "PATH": str(tmp_path) + os.pathsep + os.defpath, "PROBE_MARKER": str(marker)},
        check=True,
        capture_output=True,
        text=True,
    )
    observed = json.loads(result.stdout.splitlines()[-1])
    args = observed["args"]
    assert args[args.index("--n-gpu-layers") + 1] == layers
    assert marker.exists() == (layers == "all")
    if layers == "0":
        assert observed["devices"] == ""
        assert args[args.index("--threads") + 1] == "8"
        assert "--tensor-split" not in args
    else:
        assert observed["devices"] == "0,1"
        assert args[args.index("--tensor-split") + 1] == "1,1"
        assert "--threads" not in args


def test_inkling_example_loads_stopped():
    target = settings.CONTROL / "examples" / "inkling-2-mini.yaml"
    available = scripts.discover(settings.DEFAULT_SCRIPTS)
    instance = instances.validate(target.stem, yaml.safe_load(target.read_text()), available)
    assert not instance.autostart
    effective = instances.effective(instance, available[instance.script])
    assert effective["served_name"] == "inkling-2-mini"
    assert effective["gpus"] == []
    assert effective["host"] == "127.0.0.1"
