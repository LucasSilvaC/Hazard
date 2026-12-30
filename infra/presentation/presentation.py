import argparse
from datetime import datetime, timezone
import hashlib
import http.client
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUNTIME = ROOT / "apps/ai-worker/.runtime/presentation"
CONFIG_KEYS = {"project", "web_port", "api_port", "postgres_port"}


def load_config(path):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if set(config) != CONFIG_KEYS:
        raise ValueError("configuration must contain exactly project and the three ports")
    if not re.fullmatch(r"hazard-presentation(?:-[a-z0-9-]+)?", config["project"]):
        raise ValueError("project must be a dedicated hazard-presentation project")
    ports = [config[name] for name in ("web_port", "api_port", "postgres_port")]
    if any(type(port) is not int or not 1024 <= port <= 65535 for port in ports):
        raise ValueError("ports must be integers between 1024 and 65535")
    if len(set(ports)) != 3:
        raise ValueError("ports must be distinct")
    return config


def release_path(runtime, identifier):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", identifier):
        raise ValueError("release identifier must be a simple local name")
    return runtime / "releases" / identifier


def file_hashes(directory):
    hashes = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("release cannot contain symlinks")
        if path.is_file() and path != directory / "release.json":
            hashes[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def write_manifest(release, metadata):
    manifest = metadata | {"files": file_hashes(release), "operational_approval": False}
    (release / "release.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def verify_release(release):
    manifest = json.loads((release / "release.json").read_text(encoding="utf-8"))
    actual = file_hashes(release)
    if set(actual) != set(manifest["files"]):
        raise ValueError("release inventory changed")
    if actual != manifest["files"]:
        raise ValueError("release hash mismatch")
    return manifest


def run(command, **kwargs):
    return subprocess.run([str(part) for part in command], check=True, **kwargs)


def capture(command, **kwargs):
    return subprocess.check_output(command, text=True, encoding="utf-8", **kwargs).strip()


def npm_command():
    return shutil.which("npm.cmd" if os.name == "nt" else "npm") or "npm"


def mark_presentation(page):
    html = page.read_text(encoding="utf-8")
    if 'data-hazard-presentation="synthetic"' in html:
        return
    if "<hz-root" not in html:
        raise ValueError("Angular presentation root is missing")
    banner = ('<div role="note" data-hazard-presentation="synthetic" '
              'style="padding:12px 20px;background:#172033;color:#ffdc75;'
              'font:600 14px/1.5 system-ui,sans-serif;text-align:center">'
              'Apresentação sintética · provedor determinístico · valores fictícios · '
              'sem aprovação operacional</div>')
    page.write_text(html.replace("<hz-root", banner + "<hz-root", 1), encoding="utf-8")


def build_release(release):
    if release.exists():
        raise ValueError("release already exists; use a new identifier")
    run([npm_command(), "ci"], cwd=ROOT / "apps/web")
    run([npm_command(), "run", "build"], cwd=ROOT / "apps/web")
    release.mkdir(parents=True)
    binary = release / ("hazard-api.exe" if os.name == "nt" else "hazard-api")
    run(["go", "build", "-o", binary, "."], cwd=ROOT / "apps/api")
    shutil.copytree(ROOT / "apps/web/dist/hazard-web/browser", release / "web")
    mark_presentation(release / "web/index.html")
    for package in ("hazard_worker", "hazard_queue", "hazard_ops"):
        shutil.copytree(ROOT / "apps/ai-worker" / package, release / "worker" / package,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for lock in (ROOT / "apps/ai-worker").glob("requirements*.txt"):
        shutil.copy2(lock, release / "worker" / lock.name)
    shutil.copytree(ROOT / "infra/database", release / "infra/database")
    shutil.copytree(ROOT / "infra/presentation", release / "infra/presentation",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (release / "infra/docker").mkdir()
    shutil.copy2(ROOT / "infra/docker/compose.phase4.yaml", release / "infra/docker")
    metadata = {"schema_version": "presentation-release.v1", "scope": "synthetic-presentation-only",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "git_head": capture(["git", "rev-parse", "HEAD"], cwd=ROOT),
                "git_status": capture(["git", "status", "--short"], cwd=ROOT),
                "platform": platform.platform(), "python": platform.python_version(),
                "go": capture(["go", "version"]), "node": capture(["node", "--version"])}
    write_manifest(release, metadata)
    print(f"Built local presentation release: {release}")


def environment_python(runtime, release):
    path = runtime / "environments" / release.name
    return path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def prepare_release(release, runtime):
    verify_release(release)
    python = environment_python(runtime, release)
    if not python.exists():
        run([sys.executable, "-m", "venv", python.parent.parent])
    run([python, "-m", "pip", "install", "--no-deps", "-r", release / "worker/requirements.lock.txt",
         "-r", release / "worker/requirements-queue.lock.txt", "-r",
         release / "infra/presentation/requirements-platform.lock.txt"])
    run([python, "-m", "pip", "check"])
    print(f"Prepared locked environment: {python}")


def database_environment(config):
    return os.environ | {"HAZARD_PG_PORT": str(config["postgres_port"])}


def compose(config, release=None):
    root = release or ROOT
    return ["docker", "compose", "-p", config["project"], "-f", root / "infra/docker/compose.phase4.yaml"]


def migrate_database(config, release):
    for migration in sorted((release / "infra/database").glob("*.sql")):
        with migration.open("rb") as stream:
            run(compose(config, release) + ["exec", "-T", "postgres", "psql", "-X", "-v",
                "ON_ERROR_STOP=1", "-U", "hazard", "-d", "hazard"], stdin=stream,
                env=database_environment(config))


def backup_database(config, release, runtime):
    verify_release(release)
    directory = runtime / "backups"
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / f"{config['project']}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}.dump"
    partial = destination.with_suffix(".partial")
    with partial.open("xb") as stream:
        run(compose(config, release) + ["exec", "-T", "postgres", "pg_dump", "-Fc", "-U", "hazard", "hazard"],
            stdout=stream, env=database_environment(config))
    partial.rename(destination)
    print(f"Database backup: {destination}")


def proxy_request(handler, api_port):
    lengths = handler.headers.get_all("Content-Length", [])
    if handler.headers.get("Transfer-Encoding") or len(lengths) > 1:
        handler.send_error(400)
        return
    try:
        length = int(lengths[0]) if lengths else 0
    except ValueError:
        handler.send_error(400)
        return
    if length < 0 or length > 2 * 1024 * 1024:
        handler.send_error(413)
        return
    content = handler.rfile.read(length) if length else None
    connection = http.client.HTTPConnection("127.0.0.1", api_port, timeout=30)
    try:
        headers = {"Content-Type": handler.headers.get("Content-Type", "application/json")}
        connection.request(handler.command, handler.path, body=content, headers=headers)
        response = connection.getresponse()
        body = response.read(8 * 1024 * 1024 + 1)
        if len(body) > 8 * 1024 * 1024:
            handler.send_error(502)
            return
        handler.send_response(response.status)
        handler.send_header("Content-Type", response.getheader("Content-Type", "application/json"))
        handler.send_header("Content-Length", str(len(body)))
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        handler.wfile.write(body)
    except (OSError, http.client.HTTPException):
        handler.send_error(502, "Local API unavailable")
    finally:
        connection.close()


def create_web_server(web, web_port, api_port, worker_alive):
    class Handler(SimpleHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(30)

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(web), **kwargs)

        def do_GET(self):
            if not self.allowed_request():
                return
            route = urlsplit(self.path).path
            if route == "/presentation/health":
                self.health()
            elif route == "/healthz" or route.startswith("/v1/"):
                proxy_request(self, api_port)
            else:
                target = (web / unquote(route).lstrip("/")).resolve()
                if not target.is_relative_to(web.resolve()):
                    self.send_error(403)
                    return
                if route == "/" or route.split("/")[1] in {
                    "overview", "incidents", "review-queue", "ai-operations"
                }:
                    self.path = "/index.html"
                super().do_GET()

        def do_POST(self):
            if not self.allowed_request():
                return
            if urlsplit(self.path).path.startswith("/v1/"):
                proxy_request(self, api_port)
            else:
                self.send_error(404)

        def do_HEAD(self):
            if self.allowed_request():
                super().do_HEAD()

        def allowed_request(self):
            authorities = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            host = self.headers.get("Host")
            if host not in authorities:
                self.send_error(403)
                return False
            origin = self.headers.get("Origin")
            if origin is not None and origin != f"http://{host}":
                self.send_error(403)
                return False
            return True

        def list_directory(self, path):
            self.send_error(404)
            return None

        def end_headers(self):
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def health(self):
            alive = worker_alive()
            api_ready = False
            try:
                with urlopen(f"http://127.0.0.1:{api_port}/healthz", timeout=3) as response:
                    api_ready = response.status == 200
            except OSError:
                pass
            body = json.dumps({"scope": "synthetic-presentation-only", "api_database_ready": api_ready,
                               "worker_liveness": alive, "worker_progress": "not_assessed",
                               "operational_approval": False}).encode("utf-8")
            self.send_response(200 if api_ready and alive else 503)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer(("127.0.0.1", web_port), Handler)


def require_free_ports(config):
    for name in ("web_port", "api_port"):
        with socket.socket() as connection:
            connection.bind(("127.0.0.1", config[name]))


def wait_for_api(port, process):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("API exited during startup; inspect api.log")
        try:
            with urlopen(f"http://127.0.0.1:{port}/healthz", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("API readiness timed out; inspect api.log")


def stop_children(processes):
    for process in reversed(processes):
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def serve_release(config, release, runtime):
    verify_release(release)
    require_free_ports(config)
    python = environment_python(runtime, release)
    if not python.exists():
        raise ValueError("run prepare for this release first")
    run_directory = runtime / "run" / config["project"]
    run_directory.mkdir(parents=True, exist_ok=True)
    lock = run_directory / "instance.lock"
    with lock.open("x", encoding="utf-8") as stream:
        stream.write(str(os.getpid()))
    stop_request = run_directory / "stop.request"
    stop_request.unlink(missing_ok=True)
    stop = threading.Event()
    processes = []
    logs = []
    server = None
    handlers = {}
    try:
        run(compose(config, release) + ["up", "-d", "--wait"], env=database_environment(config))
        migrate_database(config, release)
        directory = runtime / "logs" / (config["project"] + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        directory.mkdir(parents=True)
        environment = os.environ | {"HAZARD_API_ADDR": f"127.0.0.1:{config['api_port']}",
            "HAZARD_DATABASE_URL": f"postgresql://hazard:hazard@127.0.0.1:{config['postgres_port']}/hazard",
            "HAZARD_WORKER_PROFILE": "deterministic.v1", "PYTHONPATH": str(release / "worker"),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"}
        commands = [("api", [release / ("hazard-api.exe" if os.name == "nt" else "hazard-api")]),
                    ("worker", [python, "-m", "hazard_queue", "--profile", "deterministic.v1"])]
        for name, command in commands:
            log = (directory / f"{name}.log").open("ab")
            logs.append(log)
            process = subprocess.Popen([str(part) for part in command], cwd=release,
                                       env=environment, stdout=log, stderr=log)
            processes.append(process)
            if name == "api":
                wait_for_api(config["api_port"], process)
        server = create_web_server(release / "web", config["web_port"], config["api_port"],
                                   lambda: processes[1].poll() is None)
        for name in (signal.SIGINT, signal.SIGTERM):
            handlers[name] = signal.signal(name, lambda *_: stop.set())

        def monitor():
            while not stop.wait(0.2):
                if stop_request.exists() or any(process.poll() is not None for process in processes):
                    stop.set()
            server.shutdown()

        threading.Thread(target=monitor, daemon=True).start()
        print(f"Synthetic presentation: http://127.0.0.1:{config['web_port']}; logs: {directory}", flush=True)
        server.serve_forever(poll_interval=0.2)
        if any(process.poll() is not None for process in processes):
            raise RuntimeError("A required process exited; inspect logs")
    finally:
        stop.set()
        if server:
            server.server_close()
        stop_children(processes)
        for log in logs:
            log.close()
        for name, handler in handlers.items():
            signal.signal(name, handler)
        lock.unlink(missing_ok=True)
        stop_request.unlink(missing_ok=True)
        print("Presentation processes stopped; PostgreSQL volume retained", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, default=DEFAULT_RUNTIME)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "prepare", "start", "verify", "backup"):
        command = commands.add_parser(name)
        command.add_argument("--release", required=True)
    for name in ("db-up", "db-down", "stop"):
        commands.add_parser(name)
    arguments = parser.parse_args(argv)
    config = load_config(arguments.config)
    runtime = arguments.runtime.resolve()
    if arguments.command == "stop":
        directory = runtime / "run" / config["project"]
        if not (directory / "instance.lock").exists():
            raise ValueError("no supervised presentation is registered")
        (directory / "stop.request").touch()
        deadline = time.monotonic() + 30
        while (directory / "instance.lock").exists():
            if time.monotonic() >= deadline:
                raise RuntimeError("supervisor did not stop within 30 seconds; inspect its logs")
            time.sleep(0.1)
        print("Supervised presentation stopped")
        return 0
    if arguments.command.startswith("db-"):
        action = ["up", "-d", "--wait"] if arguments.command == "db-up" else ["down"]
        run(compose(config) + action, env=database_environment(config))
        return 0
    release = release_path(runtime, arguments.release)
    if arguments.command == "build":
        build_release(release)
    elif arguments.command == "verify":
        verify_release(release)
        print("Release hashes verified; operational approval: false")
    elif arguments.command == "prepare":
        prepare_release(release, runtime)
    elif arguments.command == "backup":
        backup_database(config, release, runtime)
    else:
        serve_release(config, release, runtime)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
