"""Start the local GEOFLUX demo with an explicit market-data mode."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def research_registry_path(root: Path, config_path: Path | None = None) -> Path:
    config = config_path or root / "config" / "strategy.yaml"
    digest = hashlib.sha256(config.read_bytes()).hexdigest()[:12]
    return root / "reports" / "research-runtime" / digest / "research.sqlite"


def demo_environment(
    root: Path,
    api_port: int,
    web_port: int,
    live_context: bool = False,
    research_data: bool = False,
) -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        GEOFLUX_DATA_DIR=str(root / "data/demo"),
        GEOFLUX_CONTEXT_FIXTURE="0" if (live_context or research_data) else "1",
        GEOFLUX_REGISTRY=str(root / "reports/demo-runtime/research.sqlite"),
        GEOFLUX_CORS_ORIGINS=f"http://127.0.0.1:{web_port},http://localhost:{web_port}",
        NEXT_PUBLIC_GEOFLUX_API_BASE=f"http://127.0.0.1:{api_port}",
    )
    if live_context:
        providers = ["gdelt", "worldbank", "cftc", "defillama", "polymarket"]
        if env.get("FRED_API_KEY"):
            providers.append("fred")
        env["GEOFLUX_CONTEXT_FIXTURE"] = "0"
        env["GEOFLUX_CONTEXT_PROVIDERS"] = ",".join(providers)
    pythonpath = [str(root / "packages/engine/src"), str(root)]
    if env.get("PYTHONPATH"):
        pythonpath.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(pythonpath)
    return env


def port_in_use(port: int) -> bool:
    with socket.socket() as connection:
        connection.settimeout(0.3)
        return connection.connect_ex(("127.0.0.1", port)) == 0


def wait_for_api(process: subprocess.Popen[bytes], port: int) -> None:
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("The API stopped before it became ready.")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.2)
    raise RuntimeError("The API did not become ready.")


def stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8765)
    parser.add_argument("--web-port", type=int, default=3000)
    parser.add_argument(
        "--live-context",
        action="store_true",
        help=("Use public providers; market prices follow the selected data mode."),
    )
    parser.add_argument(
        "--data-dir", help="Validated local data folder to show instead of demo fixture"
    )
    args = parser.parse_args()
    if args.api_port == args.web_port:
        parser.error("API and web ports must differ")
    for port in (args.api_port, args.web_port):
        if port_in_use(port):
            parser.error(f"Port {port} is in use. Stop the previous demo or choose another port.")
    npm = shutil.which("npm")
    if not npm or not (ROOT / "apps/web/node_modules").is_dir():
        parser.error("Install Node dependencies with npm ci in apps/web first.")
    if shutil.disk_usage(ROOT).free < 500 * 1024 * 1024:
        print("Warning: low disk space. Free space before starting Next.js.", file=sys.stderr)
    env = demo_environment(
        ROOT,
        args.api_port,
        args.web_port,
        args.live_context,
        research_data=bool(args.data_dir),
    )
    data_dir = ROOT / "data/demo"
    if args.data_dir:
        data_dir = Path(args.data_dir).expanduser().resolve()
        if not data_dir.is_dir():
            parser.error(f"Data directory does not exist: {data_dir}")
        env["GEOFLUX_DATA_DIR"] = str(data_dir)
        env["GEOFLUX_REGISTRY"] = str(research_registry_path(ROOT))
    split = "development" if args.data_dir else "full"
    processes: list[subprocess.Popen[bytes]] = []
    try:
        # Keep research and synthetic demo runs in separate local registries.
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from geoflux_research.registry import RunRegistry; "
                "from geoflux_research.service import DEFAULT_REGISTRY, execute_run; "
                "from pathlib import Path; "
                "r = RunRegistry(DEFAULT_REGISTRY); "
                f"execute_run(Path({str(data_dir)!r}), {split!r}) if not r.history() else None",
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )
        api = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "apps.api.geoflux_api.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(args.api_port),
            ],
            cwd=ROOT,
            env=env,
            start_new_session=True,
        )
        processes.append(api)
        wait_for_api(api, args.api_port)
        web = subprocess.Popen(
            [
                npm,
                "run",
                "dev",
                "--",
                "--webpack",
                "--hostname",
                "127.0.0.1",
                "--port",
                str(args.web_port),
            ],
            cwd=ROOT / "apps/web",
            env=env,
            start_new_session=True,
        )
        processes.append(web)
        print(
            f"Open http://127.0.0.1:{args.web_port} (data: {data_dir.name}). "
            "Ctrl-C stops both services.",
            flush=True,
        )
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
        return 1
    except KeyboardInterrupt:
        return 0
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Demo could not start: {exc}", file=sys.stderr)
        return 1
    finally:
        for process in reversed(processes):
            stop(process)


if __name__ == "__main__":
    raise SystemExit(main())
