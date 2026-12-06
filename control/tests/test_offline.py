"""Control panel regression tests without a listening socket or engine process."""
import asyncio
from threading import Event

import httpx

from llmctl import cli, models, probe, settings, supervisor
from llmctl.app import create


TARGET = "qwen3-coder-2080ti/run-llama-server.sh"


def test_cli_handles_missing_metrics_and_token(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LLMCTL_HOME", str(tmp_path))
    request = httpx.Request("GET", "http://test/api/state")
    readings = {"gpus": [{"index": 0, "name": "GPU", "util": None, "mem_used": None,
                         "mem_total": 6144, "temp": None}], "instances": [], "orphans": []}
    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: httpx.Response(200, request=request, json=readings))
    assert cli.main(["status"]) == 0
    assert "-/6144 MiB" in capsys.readouterr().out
    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: httpx.Response(401, request=request))
    assert cli.main(["status"]) == 1
    assert "토큰" in capsys.readouterr().err
    assert cli.main(["start", "--force"]) == 2


def test_inventory_keeps_complete_snapshot_shards(tmp_path, monkeypatch):
    monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path))
    repo = tmp_path / "models--example--model"
    snap = repo / "snapshots" / "rev"
    snap.mkdir(parents=True)
    (snap / "config.json").write_text("[]")
    blob = repo / "blob"
    blob.write_bytes(b"GGUF")
    first = snap / "model-IQ4_NL-00001-of-00002.gguf"
    first.symlink_to(blob)
    second = snap / "model-IQ4_NL-00002-of-00002.gguf"
    second.symlink_to(repo / "missing")
    assert models.scan([], ttl=0) == []
    second.unlink()
    second.write_bytes(b"GGUFdata")
    item, = models.scan([], ttl=0)
    assert item["value"] == str(first)
    assert item["size"] == 12


def test_readiness_requires_valid_served_models():
    async def check(payload):
        def answer(request):
            assert request.url.host == "::1"
            return httpx.Response(200, json=payload)

        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as client:
            return await probe.models(client, "::", 8001)

    for payload in ([], {}, {"data": []}, {"data": None}, {"data": [None, {"id": 3}]}):
        assert asyncio.run(check(payload)) is None
    assert asyncio.run(check({"data": [{"id": "inkling-2-mini"}]})) == ["inkling-2-mini"]


def test_running_model_uses_launch_settings_until_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path / "hub"))
    monkeypatch.setattr(probe, "port_in_use", lambda port: port == 8003)
    monkeypatch.setattr(probe, "gpus", lambda: [])
    monkeypatch.setattr(supervisor, "instance_pids", lambda: {})
    cfg = settings.load(home=tmp_path / "control", create=False)
    cfg.token, cfg.base_instance, cfg.supervisor = "test-token", "inkling", "local"
    cfg.model_dirs = [str(tmp_path / "models")]
    weight = tmp_path / "models" / "Inkling.gguf"
    weight.parent.mkdir()
    weight.write_bytes(b"GGUF")

    entered, release = Event(), Event()
    active = set()

    class FakeSupervisor:
        kind = "test"

        def start(self, name, argv, env, cwd, log):
            entered.set()
            assert release.wait(5)
            active.add(name)

        def status(self, name):
            return {"running": name in active, "phase": "running" if name in active else "stopped"}

        def stop(self, name):
            active.discard(name)

        def forget(self, name):
            pass

    def engine(request):
        actual = {8001: "actual-model", 8002: "replacement"}[request.url.port]
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": actual}]})
        if request.url.path == "/v1/chat/completions":
            return httpx.Response(200, json={"port": request.url.port, "body": request.content.decode()})
        raise AssertionError(request.url)

    async def exercise():
        original_client = httpx.AsyncClient
        monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: original_client(
            transport=httpx.MockTransport(engine), **kw))
        monkeypatch.setattr(supervisor, "make", lambda cfg: FakeSupervisor())
        app = create(cfg)
        async with app.router.lifespan_context(app), original_client(
            transport=httpx.ASGITransport(app=app), base_url="http://test",
            headers={"Authorization": "Bearer test-token"},
        ) as client:
            mgr = app.state.mgr
            initial = {"script": TARGET, "env": {"MODEL_PATH": "~/models/Inkling.gguf",
                       "LLAMA_PORT": "8001", "LLAMA_N_GPU_LAYERS": "0", "SERVED_MODEL_NAME": "inkling-2-mini"}}
            url = "/api/instances/inkling"

            async def put(path, data):
                response = await client.put(path, json={"data": data})
                assert response.status_code == 200, response.text

            await put(url, initial)
            entries = (await client.get("/api/models")).json()["models"]
            assert entries[0]["instances"] == ["inkling"]
            await put("/api/instances/other", {**initial, "env": {
                **initial["env"], "SERVED_MODEL_NAME": "other"}})
            start = asyncio.create_task(client.post(url + "/start"))
            try:
                assert await asyncio.to_thread(entered.wait, 5)
                assert (await client.delete(url)).status_code == 400
                assert (await client.post(url + "/stop")).status_code == 400
                assert (await client.post("/api/instances/other/start")).status_code == 400
            finally:
                release.set()
            assert (await start).status_code == 200
            await mgr.refresh()
            assert {m["id"] for m in (await client.get("/v1/models")).json()["data"]} == {"actual-model", "default"}

            await put(url, {**initial, "env": {**initial["env"], "LLAMA_PORT": "65536"}})
            assert (await client.post(url + "/restart")).status_code == 400
            await put(url, {**initial, "env": {**initial["env"], "LLAMA_PORT": "8003"}})
            assert (await client.post(url + "/restart")).status_code == 400
            assert active == {"inkling"}
            await put(url, {**initial, "env": {**initial["env"], "LLAMA_PORT": "8002",
                                              "SERVED_MODEL_NAME": "replacement"}})
            await mgr.refresh()
            assert mgr.describe("inkling")["drift"] is True
            response = await client.post("/v1/chat/completions", json={"model": "inkling"})
            assert response.json()["port"] == 8001 and '"actual-model"' in response.json()["body"]

            assert (await client.post(url + "/restart")).status_code == 200
            await mgr.refresh()
            response = await client.post("/v1/chat/completions", json={"model": "default"})
            assert response.json()["port"] == 8002 and '"replacement"' in response.json()["body"]
            assert (await client.post(url + "/stop")).json()["state"] == "stopped"
            assert (await client.get("/v1/models")).json()["data"] == []

    asyncio.run(exercise())


def test_gateway_allows_listed_browser_origins(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "gpus", lambda: [])
    monkeypatch.setattr(supervisor, "instance_pids", lambda: {})
    cfg = settings.load(home=tmp_path / "control", create=False)
    cfg.token, cfg.supervisor = "test-token", "local"
    app = create(cfg)

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            pre = await client.options("/v1/chat/completions", headers={
                "Origin": "https://33modeling.pages.dev", "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
                "Access-Control-Request-Private-Network": "true"})
            assert pre.status_code == 204
            assert pre.headers["access-control-allow-origin"] == "https://33modeling.pages.dev"
            assert pre.headers["access-control-allow-private-network"] == "true"
            assert "POST" in pre.headers["access-control-allow-methods"]
            got = await client.get("/v1/models", headers={"Origin": "http://192.168.0.5:4173"})
            assert got.status_code == 200 and got.headers["access-control-allow-origin"] == "http://192.168.0.5:4173"
            bad = await client.options("/v1/models", headers={"Origin": "https://evil.example",
                                                              "Access-Control-Request-Method": "GET"})
            assert bad.status_code == 403 and "access-control-allow-origin" not in bad.headers
            plain = await client.get("/v1/models", headers={"Origin": "https://evil.example"})
            assert "access-control-allow-origin" not in plain.headers
            api = await client.get("/api/state", headers={"Origin": "https://33modeling.pages.dev",
                                                         "Authorization": "Bearer test-token"})
            assert "access-control-allow-origin" not in api.headers

    asyncio.run(exercise())
