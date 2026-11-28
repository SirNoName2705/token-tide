"""Serve a read-only quota snapshot alongside the Ingress login terminal."""

import asyncio
import json
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Literal

import discovery
from ttide.cli import cycle, display, error_text, next_poll
from ttide.config import Config, xdg
from ttide.logger import setup

WEB = Path("/run/ttide-web")


class Options(Config):
    terminal_debug: bool = False
    scheduler_enabled: bool | None = None
    mode: Literal["setup", "run"] | None = None

    @property
    def enabled(self):
        if self.scheduler_enabled is not None:
            return self.scheduler_enabled
        return self.mode == "run"


def publish(options, report=None, discovery_id=None):
    snapshot = {
        "enabled": options.enabled,
        "discovery_id": discovery_id,
        "updated": datetime.now().astimezone().isoformat() if report else None,
        "report": report.model_dump(mode="json") if report else None,
    }
    temporary = WEB / "status.tmp"
    temporary.write_text(json.dumps(snapshot))
    temporary.chmod(0o644)
    temporary.replace(WEB / "status.json")


async def serve(options):
    discovery_id = None
    report = None

    async def announce():
        nonlocal discovery_id
        discovery_id = await discovery.announce()
        publish(options, report, discovery_id)

    async with asyncio.TaskGroup() as tasks:
        tasks.create_task(announce())
        directory = xdg("XDG_STATE_HOME", ".local/state")
        setup(directory / "logs")
        refresh = asyncio.Event()
        asyncio.get_running_loop().add_signal_handler(signal.SIGUSR1, refresh.set)
        (WEB / "service.pid").write_text(str(os.getpid()))
        interval = options.poll_interval_minutes * 60
        previous = None
        deadline = 0
        while True:
            scheduled = time.time() >= deadline
            report = await cycle(options, directory, scheduled and options.enabled)
            publish(options, report, discovery_id)
            if scheduled:
                if report != previous or any(
                    d.action == "triggered" for d in report.decisions.values()
                ):
                    stamp = datetime.now().astimezone()
                    label = "Quota check" if options.enabled else "Schedule preview"
                    print(f"{stamp:%Y-%m-%d %H:%M %Z} · {label}")
                    display(report, False, compact=True)
                    previous = report
                deadline = (
                    next_poll(options, report)
                    if options.enabled
                    else time.time() + interval
                )
            try:
                await asyncio.wait_for(refresh.wait(), max(0, deadline - time.time()))
            except TimeoutError:
                pass
            refresh.clear()


if __name__ == "__main__":
    try:
        options = Options.model_validate_json(Path("/data/options.json").read_bytes())
        if sys.argv[1:] == ["--prepare"]:
            publish(options)
            print(7 if options.terminal_debug else 3)
            sys.exit(0)
        print("Scheduler active." if options.enabled else "Scheduler paused.")
        asyncio.run(serve(options))
    except (OSError, ValueError) as exc:
        raise SystemExit(error_text(exc))
