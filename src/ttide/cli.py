import argparse
import asyncio
import fcntl
import os
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from . import providers
from .config import read_config, xdg
from .logger import logger, setup
from .models import PlannedWindow, Report, State
from .scheduler import FIVE_HOURS, WEEK, calendar, decide


@contextmanager
def tick_lock(directory, write):
    if not write:
        yield
        return
    with (directory / "tick.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def save(path, state):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(state.model_dump_json(indent=2))
    os.replace(temporary, path)


async def cycle(config, directory, write):
    path = directory / "state.json"
    with tick_lock(directory, write):
        state = (
            State.model_validate_json(path.read_bytes()) if path.exists() else State()
        )
        report = Report()
        checked_at = int(time.time())
        for name, fetch in (("agy", providers.agy), ("codex", providers.codex)):
            slots, warnings = calendar(config, checked_at, name)
            report.warnings.extend(f"{name}: {warning}" for warning in warnings)
            for slot in slots:
                end = slot.start + FIVE_HOURS
                if end > checked_at:
                    report.planned_windows[name] = PlannedWindow(
                        start=datetime.fromtimestamp(slot.start).astimezone(),
                        end=datetime.fromtimestamp(end).astimezone(),
                    )
                    break
            try:
                binary = os.path.expanduser(getattr(config.paths, f"{name}_bin"))
                if "/" in binary:
                    binary = os.path.abspath(binary)
                snapshot = await fetch(binary, getattr(config.preferences, name))
                report.providers[name] = snapshot
                for group in snapshot.groups:
                    now = int(time.time())
                    decision = decide(name, group, config, slots, state, now)
                    report.decisions[f"{name}/{group.name}"] = decision
                    if write and decision.action == "trigger":
                        # A timeout may occur after acceptance. Recheck on the next poll.
                        for b in group.buckets:
                            obs = state.observations[f"{name}/{b.id}"]
                            obs.triggered_until = max(
                                obs.triggered_until,
                                now + config.poll_interval_minutes * 60,
                            )
                        save(path, state)
                        try:
                            await providers.trigger(name, binary, group.model)
                        except (OSError, RuntimeError, TimeoutError) as exc:
                            decision.action = "trigger failed"
                            report.errors[f"{name}/{group.name}"] = error_text(exc)
                            logger.error(
                                "Trigger failed for %s/%s: %s",
                                name,
                                group.name,
                                error_text(exc),
                            )
                            continue
                        for b in group.buckets:
                            obs = state.observations[f"{name}/{b.id}"]
                            duration = FIVE_HOURS if b.window == "5h" else WEEK
                            obs.triggered_until = (
                                min(now + duration, obs.reset)
                                if obs.reset > now
                                else now + duration
                            )
                        decision.action = "triggered"
                        logger.info(
                            "Triggered %s/%s with %s", name, group.name, group.model
                        )
            except (OSError, RuntimeError, ValueError, TimeoutError) as exc:
                report.errors[name] = error_text(exc)
                logger.error("%s: %s", name, report.errors[name])
            if write:
                save(path, state)
        return report


def error_text(exc):
    if isinstance(exc, ValidationError):
        return "; ".join(
            f"{e['loc']}: {e['msg']}" for e in exc.errors(include_input=False)
        )
    return str(exc) or type(exc).__name__


def display(report, json_output, *, compact=False):
    if json_output:
        print(report.model_dump_json(indent=2))
        return
    for warning in report.warnings:
        print(f"Config: {warning}")
    for name, snapshot in report.providers.items():
        for group in snapshot.groups:
            key = f"{name}/{group.name}"
            d = report.decisions[key]
            when = f" · {d.next_check:%Y-%m-%d %H:%M %Z}" if d.next_check else ""
            error = f" · {report.errors[key]}" if key in report.errors else ""
            sys.stdout.write(
                f"{key} ({group.model or 'unknown model'}): {d.action}{when}{error}\n"
            )
            for bucket in group.buckets:
                reset = bucket.reset_time
                timing = (
                    f"resets {reset.astimezone():%Y-%m-%d %H:%M %Z}"
                    if reset is not None and reset.timestamp() > 0
                    else "reset unknown"
                )
                sys.stdout.write(
                    f"  {bucket.window}: {bucket.remaining_fraction:.1%} remaining · {timing}\n"
                )
        if snapshot.credits:
            print(f"Codex reset credits: {snapshot.credits.availableCount} available")
            if compact:
                continue
            for credit in snapshot.credits.credits:
                print(
                    f"  {credit.title} ({credit.status}) expires {credit.expiresAt.astimezone()}"
                )
    for name, message in report.errors.items():
        if name not in report.decisions:
            sys.stderr.write(f"{name}: {message}\n")


async def execute(config, command, *, dry_run=False, json_output=False):
    directory = xdg("XDG_STATE_HOME", ".local/state")
    setup(directory / "logs")
    while True:
        report = await cycle(
            config,
            directory,
            command == "daemon" or (command == "tick" and not dry_run),
        )
        display(report, json_output)
        if command != "daemon":
            return int(bool(report.errors))
        await asyncio.sleep(max(0, next_poll(config, report) - time.time()))


def next_poll(config, report):
    deadlines = [time.time() + config.poll_interval_minutes * 60]
    deadlines.extend(
        decision.next_check.timestamp()
        for decision in report.decisions.values()
        if decision.next_check and decision.action in ("wait", "observe")
    )
    return min(deadlines)


def main():
    parser = argparse.ArgumentParser(prog="ttide")
    parser.add_argument(
        "--config", type=Path, default=xdg("XDG_CONFIG_HOME", ".config") / "config.toml"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "tick", "daemon"):
        sub = commands.add_parser(name)
        sub.add_argument("--json", action="store_true")
        if name == "tick":
            sub.add_argument("--dry-run", action="store_true")
    try:
        args = parser.parse_args()
        return asyncio.run(
            execute(
                read_config(args.config),
                args.command,
                dry_run=getattr(args, "dry_run", False),
                json_output=args.json,
            )
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"ttide: {error_text(exc)}\n")
    except KeyboardInterrupt:
        return 130
