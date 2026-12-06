"""Paths and control/config.yaml.

LLMCTL_HOME holds everything machine-local (config.yaml, instances/, logs/, state/). It defaults to control/ so a
plain checkout works; tests point it at a temporary directory.
"""
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]  # the vllm-setting checkout
CONTROL = REPO / "control"
WEB = CONTROL / "web"

DEFAULT_SCRIPTS = ["targets/*.sh", "qwen3-coder-2080ti/run-*.sh"]


@dataclass
class Config:
    home: Path
    listen: str = "0.0.0.0"
    port: int = 8700
    token: str = ""
    gateway_key: str = ""
    aliases: dict = field(default_factory=dict)
    scripts: list = field(default_factory=lambda: list(DEFAULT_SCRIPTS))
    envs_dir: Path = Path("~/.local/share/llm-envs").expanduser()
    supervisor: str = "auto"  # auto | systemd | local
    pass_env: list = field(default_factory=lambda: ["HF_HOME", "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "CUDA_HOME",
                                                    "LD_LIBRARY_PATH", "VLLM_CACHE_ROOT", "TRANSFORMERS_CACHE"])
    stop_timeout: int = 60
    poll_seconds: float = 2.0
    # The instance the panel treats as the reference: listed first, the default model of the gateway, and the
    # source of settings when a variant of the same architecture is made from the model list.
    base_instance: str = "qwen38-fp8"
    # Folders with local models (HF-format directories or .gguf files) besides the HuggingFace cache.
    model_dirs: list = field(default_factory=lambda: ["~/models"])
    # Web pages allowed to call the /v1 gateway from a browser (fnmatch patterns on the Origin header).
    # The 33modeling creative apps (storyboard, storybook, image) call it directly from the page.
    cors_origins: list = field(default_factory=lambda: [
        "https://33modeling.pages.dev", "https://*.33modeling.pages.dev",
        "http://localhost", "http://localhost:*", "http://127.0.0.1", "http://127.0.0.1:*",
        "http://10.*", "http://192.168.*", "http://172.*", "http://100.*"])

    @property
    def instances_dir(self):
        return self.home / "instances"

    @property
    def logs_dir(self):
        return self.home / "logs"

    @property
    def state_dir(self):
        return self.home / "state"

    @property
    def path(self):
        return self.home / "config.yaml"


def load(home=None, create=True):
    home = Path(home or os.environ.get("LLMCTL_HOME") or CONTROL).expanduser().resolve()
    cfg = Config(home=home)
    data = {}
    if cfg.path.exists():
        data = yaml.safe_load(cfg.path.read_text()) or {}
    for key in ("listen", "port", "token", "gateway_key", "aliases", "scripts", "supervisor", "pass_env",
                "stop_timeout", "poll_seconds", "base_instance", "model_dirs", "cors_origins"):
        if key in data and data[key] is not None:
            setattr(cfg, key, data[key])
    if data.get("envs_dir"):
        cfg.envs_dir = Path(str(data["envs_dir"])).expanduser()
    if os.environ.get("LLMCTL_SCRIPTS"):
        cfg.scripts = os.environ["LLMCTL_SCRIPTS"].split(":")
    if os.environ.get("LLMCTL_BASE"):
        cfg.base_instance = os.environ["LLMCTL_BASE"]
    if os.environ.get("LLMCTL_MODEL_DIRS"):
        cfg.model_dirs = os.environ["LLMCTL_MODEL_DIRS"].split(":")
    if os.environ.get("LLMCTL_ENVS_DIR"):
        cfg.envs_dir = Path(os.environ["LLMCTL_ENVS_DIR"]).expanduser()
    if os.environ.get("LLMCTL_SUPERVISOR"):
        cfg.supervisor = os.environ["LLMCTL_SUPERVISOR"]
    if os.environ.get("LLMCTL_PORT"):
        cfg.port = int(os.environ["LLMCTL_PORT"])
    for d in (cfg.instances_dir, cfg.logs_dir, cfg.state_dir):
        d.mkdir(parents=True, exist_ok=True)
    if create and not cfg.token:
        cfg.token = secrets.token_urlsafe(24)
        data["token"] = cfg.token
        for key, value in (("listen", cfg.listen), ("port", cfg.port)):
            data.setdefault(key, value)
        data.setdefault("aliases", {})
        cfg.path.write_text("# llmctl settings (machine-local, not in git). See docs/control.md.\n"
                            + yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
        cfg.path.chmod(0o600)
    return cfg
