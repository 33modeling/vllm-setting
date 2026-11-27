"""Instance lifecycle and the 2-second monitor loop that turns unit state + /v1/models into a display state."""
import asyncio
import json
import os
import time
from pathlib import Path

import httpx

from . import instances as I
from . import probe, scripts as S, supervisor as SV
from .settings import REPO

BASE_ENV = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "SHELL")
UNRESPONSIVE_AFTER = 3  # failed checks in a row after being ready


class Manager:
    def __init__(self, cfg):
        self.cfg = cfg
        self.sup = SV.make(cfg)
        self.store = I.Store(cfg)
        self.client = httpx.AsyncClient()
        self.live = {}  # name -> runtime info
        self.gpu = []
        self.orphans = []
        self.busy = {}  # name -> "starting"/"stopping" while a call is in flight
        self.reload()

    # ---- definitions -------------------------------------------------------------------------------------------
    def reload(self):
        self.scripts = S.discover(self.cfg.scripts)
        self.instances, self.errors = self.store.load_all(self.scripts)

    def _state_file(self, name):
        return self.cfg.state_dir / f"{name}.run.json"

    def _run_record(self, name):
        try:
            record = json.loads(self._state_file(name).read_text())
            return record if isinstance(record, dict) else {}
        except (OSError, ValueError):
            return {}

    def _running_settings(self, name, inst):
        return self._run_record(name).get("effective") or I.effective(inst, self.scripts[inst.script])

    def log_path(self, name):
        return self.cfg.logs_dir / f"{name}.log"

    def describe(self, name):
        inst = self.instances[name]
        script = self.scripts[inst.script]
        eff = I.effective(inst, script)
        rec = self._run_record(name)
        rt = self.live.get(name, {})
        state = self.busy.get(name) or rt.get("state", "stopped")
        drift = bool(rec.get("hash")) and rt.get("running") and rec.get("hash") != I.spec_hash(inst, inst.script)
        return {**inst.as_dict(), **eff, "title": script.title, "state": state, "code": rt.get("code"),
                "since": rt.get("since"), "ready_since": rt.get("ready_since"), "served": rt.get("served"),
                "error_tail": rt.get("error_tail"), "drift": drift, "started_at": rec.get("started"),
                "gpu_mem": rt.get("gpu_mem", 0), "pids": rt.get("pids", []),
                "base": name == self.cfg.base_instance}

    # ---- actions -----------------------------------------------------------------------------------------------
    def conflicts(self, name, own_port_free=True):
        inst = self.instances[name]
        eff = I.effective(inst, self.scripts[inst.script])
        problems = []
        if eff["port"] is None or not 1 <= eff["port"] <= 65535:
            problems.append(("error", "포트는 1~65535 사이여야 합니다"))
        for other, oi in self.instances.items():
            if other == name or not (self.live.get(other, {}).get("running") or other in self.busy):
                continue
            oe = self._running_settings(other, oi)
            if oe["port"] == eff["port"]:
                problems.append(("error", f"포트 {eff['port']}를 '{other}'가 쓰고 있습니다"))
            if oe["served_name"] and oe["served_name"] == eff["served_name"]:
                problems.append(("error", f"서빙 이름 '{eff['served_name']}'을 '{other}'도 쓰고 있어 게이트웨이가 "
                                          "구분하지 못합니다. SERVED_MODEL_NAME을 바꾸세요"))
            shared = set(oe["gpus"]) & set(eff["gpus"])
            if shared:
                problems.append(("warn", f"GPU {','.join(sorted(shared))}를 '{other}'도 쓰고 있습니다"))
        if own_port_free and eff["port"] and not any(p[0] == "error" for p in problems) \
                and probe.port_in_use(eff["port"]):
            problems.append(("error", f"포트 {eff['port']}를 관리판 밖의 프로세스가 쓰고 있습니다"))
        return problems

    async def start(self, name, force=False):
        if name not in self.instances:
            raise KeyError(name)
        if self.live.get(name, {}).get("running") or name in self.busy:
            raise ValueError("이미 실행 중입니다")
        problems = self.conflicts(name)
        blocking = [m for level, m in problems if level == "error" or (level == "warn" and not force)]
        if blocking:
            raise ValueError(" / ".join(blocking))
        inst = self.instances[name]
        script = self.scripts[inst.script]
        env = {k: os.environ[k] for k in (*BASE_ENV, *self.cfg.pass_env) if os.environ.get(k)}
        env.update({k: os.path.expanduser(v) if v.startswith("~") else v for k, v in inst.env.items()})
        env[script.var_for("PID_FILE")] = str(self.cfg.state_dir / f"{name}.pid")
        env["LLMCTL_INSTANCE"] = name
        env["PYTHONUNBUFFERED"] = "1"
        log = self.log_path(name)
        with open(log, "a") as f:
            f.write(f"\n===== llmctl: start {name} ({inst.script}) {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        self._state_file(name).write_text(json.dumps({"started": time.time(), "hash": I.spec_hash(inst, inst.script),
                                                      "effective": I.effective(inst, script),
                                                      "log_offset": log.stat().st_size}))
        self.busy[name] = "starting"
        try:
            await asyncio.to_thread(self.sup.start, name, ["/usr/bin/env", "bash", str(REPO / inst.script)], env,
                                    REPO, log)
        finally:
            self.busy.pop(name, None)
        self.live[name] = {"running": True, "state": "starting", "since": time.time(), "fails": 0}

    async def stop(self, name):
        if name in self.busy:
            raise ValueError("다른 동작이 진행 중입니다")
        self.busy[name] = "stopping"
        try:
            await asyncio.to_thread(self.sup.stop, name)
            await asyncio.to_thread(self.sup.forget, name)
        finally:
            self.busy.pop(name, None)
        self.live[name] = {"running": False, "state": "stopped"}
        with open(self.log_path(name), "a") as f:
            f.write(f"===== llmctl: stopped {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")

    async def restart(self, name, force=False):
        if name in self.busy:
            raise ValueError("다른 동작이 진행 중입니다")
        if not self.live.get(name, {}).get("running"):
            await self.start(name, force=force)
            return
        inst = self.instances[name]
        desired = I.effective(inst, self.scripts[inst.script])
        current = self._running_settings(name, inst)
        # A running instance can retain its existing GPU allocation on restart.
        allow_shared = force or set(desired["gpus"]) <= set(current["gpus"])
        problems = self.conflicts(name, own_port_free=desired["port"] != current["port"])
        blocking = [m for level, m in problems if level == "error" or not allow_shared]
        if blocking:
            raise ValueError(" / ".join(blocking))
        await self.stop(name)
        await self.start(name, force=allow_shared)

    async def autostart(self):
        await self.refresh()
        for name, inst in self.instances.items():
            if inst.autostart and not self.live.get(name, {}).get("running"):
                try:
                    await self.start(name)
                except (ValueError, RuntimeError) as exc:
                    self.live[name] = {"running": False, "state": "failed", "error_tail": f"자동 시작 실패: {exc}"}

    # ---- monitoring --------------------------------------------------------------------------------------------
    def tail(self, name, lines=40, since_start=True):
        p = self.log_path(name)
        if not p.exists():
            return ""
        offset = self._run_record(name).get("log_offset", 0) if since_start else 0
        with p.open("rb") as f:
            size = f.seek(0, 2)
            start = max(offset, size - 65536)
            f.seek(start)
            text = f.read().decode(errors="replace")
        return "\n".join(text.splitlines()[-lines:])

    async def refresh(self):
        pid_map = await asyncio.to_thread(SV.instance_pids)
        self.gpu = await asyncio.to_thread(probe.gpus)
        mem = {}
        orphans = []
        for g in self.gpu:
            for p in g["procs"]:
                owner = pid_map.get(p["pid"])
                p["instance"] = owner
                if owner:
                    mem[owner] = mem.get(owner, 0) + (p["mem"] or 0)
                else:
                    orphans.append({**p, "gpu": g["index"], "cmd": _cmdline(p["pid"])})
        self.orphans = orphans
        for name in list(self.instances):
            if name in self.busy:
                continue
            previous = self.live.get(name)
            st = await asyncio.to_thread(self.sup.status, name)
            inst = self.instances.get(name)
            if inst is None or name in self.busy or self.live.get(name) is not previous:
                continue
            rt = self.live.setdefault(name, {"running": False, "state": "stopped"})
            rt["gpu_mem"] = mem.get(name, 0)
            rt["pids"] = sorted(pid for pid, owner in pid_map.items() if owner == name)
            if st["phase"] == "stopping":
                rt.update(running=True, state="stopping")
                continue
            if not st["running"]:
                if st["phase"] == "exited":
                    if rt.get("state") != "failed" or rt.get("code") != st["code"]:
                        rt.update(running=False, state="failed" if st["code"] else "stopped", code=st["code"],
                                  error_tail=self.tail(name, 30))
                else:
                    if rt.get("state") != "failed":
                        rt.update(running=False, state="stopped", code=None)
                continue
            if not rt.get("running"):
                rec = self._run_record(name)
                # Records from before effective settings were tracked can be upgraded if the definition still matches.
                if rec.get("hash") and "effective" not in rec and rec["hash"] == I.spec_hash(inst, inst.script):
                    rec["effective"] = I.effective(inst, self.scripts[inst.script])
                    self._state_file(name).write_text(json.dumps(rec))
                rt.update(running=True, state="starting", since=rec.get("started", time.time()), fails=0,
                          error_tail=None, code=None)
            eff = self._running_settings(name, inst)
            served = await probe.models(self.client, eff["host"], eff["port"]) if eff["port"] else None
            if self.live.get(name) is not rt or name in self.busy or name not in self.instances:
                continue
            if served is not None:
                if rt["state"] != "ready":
                    rt["ready_since"] = time.time()
                rt.update(state="ready", served=served, fails=0)
            else:
                rt["fails"] = rt.get("fails", 0) + 1
                if rt["state"] in ("ready", "unresponsive") and rt["fails"] >= UNRESPONSIVE_AFTER:
                    rt["state"] = "unresponsive"
                elif rt["state"] not in ("ready", "unresponsive"):
                    rt["state"] = "starting"

    async def loop(self):
        while True:
            try:
                self.reload()
                await self.refresh()
            except Exception as exc:  # keep monitoring whatever one round hits
                print(f"[llmctl] monitor round failed: {exc!r}", flush=True)
            await asyncio.sleep(self.cfg.poll_seconds)

    # ---- gateway routing ---------------------------------------------------------------------------------------
    def default_model(self):
        """aliases.default, else the base instance's serving name."""
        if self.cfg.aliases.get("default"):
            return self.cfg.aliases["default"]
        inst = self.instances.get(self.cfg.base_instance)
        if not inst:
            return ""
        if self.live.get(inst.name, {}).get("running"):
            return self._running_settings(inst.name, inst)["served_name"]
        return I.effective(inst, self.scripts[inst.script])["served_name"]

    def free_port(self, start=8001):
        used = {I.effective(i, self.scripts[i.script])["port"] for i in self.instances.values()}
        port = start
        while port in used or probe.port_in_use(port):
            port += 1
        return port

    def route(self, model):
        if not isinstance(model, str):
            return None, None, model
        if not model or (model == "default" and "default" not in self.cfg.aliases):
            model = self.default_model()
        model = self.cfg.aliases.get(model, model)
        for name, inst in self.instances.items():
            rt = self.live.get(name, {})
            if rt.get("state") != "ready" or name in self.busy:
                continue
            eff = self._running_settings(name, inst)
            served = rt.get("served") or []
            if model in served:
                return name, eff, model
            if model in (name, eff["served_name"]) and served:
                return name, eff, served[0]
        return None, None, model

    def ready_models(self):
        out = []
        for name in self.instances:
            rt = self.live.get(name, {})
            if rt.get("state") == "ready" and name not in self.busy:
                for m in rt.get("served") or []:
                    out.append({"id": m, "object": "model", "owned_by": f"llmctl:{name}"})
        aliases = dict(self.cfg.aliases)
        aliases.setdefault("default", self.default_model())
        for alias in aliases:
            _, _, target = self.route(alias)
            if target and target != alias and any(m["id"] == target for m in out):
                out.append({"id": alias, "object": "model", "owned_by": f"llmctl:alias->{target}"})
        return out


def _cmdline(pid):
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()[:300]
    except OSError:
        return ""
