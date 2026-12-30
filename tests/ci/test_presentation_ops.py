import importlib.util
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]


def load_operations():
    location = ROOT / "infra/presentation/presentation.py"
    spec = importlib.util.spec_from_file_location("hazard_presentation", location)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_configuration_rejects_remote_or_shared_ports(tmp_path):
    operations = load_operations()
    config = {"project": "hazard-presentation-test", "web_port": 8180,
              "api_port": 8181, "postgres_port": 55460}
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    assert operations.load_config(path)["api_port"] == 8181
    for patch in ({"api_port": 8180}, {"web_port": 0}, {"postgres_port": True},
                  {"project": "existing-unrelated"}, {"database_url": "postgres://remote"}):
        path.write_text(json.dumps(config | patch), encoding="utf-8")
        with pytest.raises(ValueError):
            operations.load_config(path)


def test_release_verification_rejects_changed_and_extra_files(tmp_path):
    operations = load_operations()
    release = tmp_path / "release"
    release.mkdir()
    (release / "payload").write_text("original", encoding="utf-8")
    operations.write_manifest(release, {"scope": "synthetic-presentation-only"})
    operations.verify_release(release)
    (release / "payload").write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        operations.verify_release(release)
    (release / "payload").write_text("original", encoding="utf-8")
    (release / "extra").write_text("unexpected", encoding="utf-8")
    with pytest.raises(ValueError, match="inventory"):
        operations.verify_release(release)


@pytest.mark.parametrize("identifier", ["../other", "a/b", "C:/release", "", "a b"])
def test_release_identifier_cannot_escape_runtime(tmp_path, identifier):
    with pytest.raises(ValueError):
        load_operations().release_path(tmp_path, identifier)


def test_clean_environment_includes_conditional_platform_dependencies(tmp_path, monkeypatch):
    operations = load_operations()
    release = tmp_path / "releases/demo"
    release.mkdir(parents=True)
    operations.write_manifest(release, {})
    python = operations.environment_python(tmp_path, release)
    python.parent.mkdir(parents=True)
    python.touch()
    commands = []
    monkeypatch.setattr(operations.subprocess, "run", lambda command, **kwargs: commands.append(command))
    operations.prepare_release(release, tmp_path)
    install = commands[0]
    locks = [Path(install[index + 1]).name for index, argument in enumerate(install) if argument == "-r"]
    assert locks == ["requirements.lock.txt", "requirements-queue.lock.txt", "requirements-platform.lock.txt"]
    requirement = (ROOT / "infra/presentation/requirements-platform.lock.txt").read_text(encoding="utf-8")
    assert requirement.strip() == 'tzdata==2026.6; sys_platform == "win32"'


def test_presentation_bundle_identifies_synthetic_provider_and_fictitious_cost(tmp_path):
    operations = load_operations()
    page = tmp_path / "index.html"
    page.write_text("<body><hz-root></hz-root></body>", encoding="utf-8")
    operations.mark_presentation(page)
    html = page.read_text(encoding="utf-8")
    assert html.index("Apresentação sintética") < html.index("<hz-root")
    assert "provedor determinístico" in html
    assert "valores fictícios" in html
    assert "sem aprovação operacional" in html
    operations.mark_presentation(page)
    assert page.read_text(encoding="utf-8") == html


def test_stop_waits_for_supervisor_to_finish_before_returning(tmp_path):
    operations = load_operations()
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"project": "hazard-presentation-stop", "web_port": 8180,
                                 "api_port": 8181, "postgres_port": 55460}), encoding="utf-8")
    directory = tmp_path / "run/hazard-presentation-stop"
    directory.mkdir(parents=True)
    lock = directory / "instance.lock"
    lock.touch()

    def supervisor():
        while not (directory / "stop.request").exists():
            time.sleep(0.01)
        time.sleep(0.1)
        lock.unlink()

    thread = threading.Thread(target=supervisor)
    thread.start()
    try:
        assert operations.main(["--config", str(config), "--runtime", str(tmp_path), "stop"]) == 0
        assert not lock.exists()
    finally:
        thread.join(timeout=3)


def test_built_web_supports_spa_api_and_readiness_without_exposing_files(tmp_path):
    operations = load_operations()
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<title>Hazard local synthetic</title>", encoding="utf-8")
    (tmp_path / "secret").write_text("must not escape", encoding="utf-8")

    class ApiHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def do_POST(self):
            content = self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(content)

    upstream = ThreadingHTTPServer(("127.0.0.1", 0), ApiHandler)
    server = operations.create_web_server(web, 0, upstream.server_port, lambda: True)
    for instance in (upstream, server):
        threading.Thread(target=instance.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with urlopen(base + "/review-queue") as response:
            assert response.read() == b"<title>Hazard local synthetic</title>"
        with urlopen(Request(base + "/v1/imports/asrs", data=b'{"synthetic":true}',
                             headers={"Content-Type": "application/json"})) as response:
            assert response.status == 201
            assert json.loads(response.read()) == {"synthetic": True}
        with urlopen(base + "/presentation/health") as response:
            assert json.loads(response.read())["worker_liveness"] is True
        for headers in ({"Host": "external.example"}, {"Origin": "https://external.example"}):
            with pytest.raises(HTTPError) as error:
                urlopen(Request(base + "/v1/imports/asrs", data=b"{}", headers=headers))
            assert error.value.code == 403
        with urlopen(Request(base + "/v1/imports/asrs", data=b"{}", headers={"Origin": base})) as response:
            assert response.status == 201
        with pytest.raises(HTTPError) as error:
            urlopen(Request(base + "/", method="HEAD", headers={"Host": "external.example"}))
        assert error.value.code == 403
        for path in ("/%2e%2e/secret", "/missing.js", "/"):
            if path == "/":
                with urlopen(base + path) as response:
                    assert b"Hazard" in response.read()
                continue
            with pytest.raises(HTTPError) as error:
                urlopen(base + path)
            assert error.value.code in {403, 404}
    finally:
        for instance in (server, upstream):
            instance.shutdown()
            instance.server_close()
