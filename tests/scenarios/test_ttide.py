import asyncio
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

from ttide import providers
from ttide.cli import cycle
from ttide.config import LEGACY_AGY_PREFERENCES, Config, Target
from ttide.models import Bucket, Group, Snapshot, State
from ttide.scheduler import calendar, decide


def stamp(clock):
    return int(datetime.fromisoformat(f"2026-11-27T{clock}").timestamp())


def group(now, windows=("5h", "weekly"), remaining=1):
    return Group(
        name="one",
        model="small",
        buckets=[
            Bucket(
                id=w,
                window=w,
                remaining_fraction=remaining,
                reset_time=now + (18000 if w == "5h" else 604800),
            )
            for w in windows
        ],
    )


class Scheduling(unittest.TestCase):
    def action(self, clock, windows, provider="agy", state=None, config=None):
        now = stamp(clock)
        config = config or Config()
        return decide(
            provider,
            group(now, windows),
            config,
            calendar(config, now)[0],
            state or State(),
            now,
        )

    def test_hold_and_weekly_only(self):
        decision = self.action("03:30", ["weekly", "5h"])
        self.assertEqual(decision.next_check.timestamp(), stamp("05:00"))
        self.assertEqual(self.action("03:30", ["weekly"]).action, "trigger")
        self.assertEqual(self.action("05:00", ["weekly", "5h"]).action, "trigger")

    def test_overlapping_targets(self):
        cfg = Config()
        cfg.targets.append(
            Target(time="12:00", desired_remaining="1h", hold_before="3h")
        )
        slots, warnings = calendar(cfg, stamp("08:00"))
        self.assertEqual(len(warnings), 1)
        self.assertEqual({s.label for s in slots}, {"09:00"})

    def test_codex_rounded_zero(self):
        state = State()
        self.assertEqual(self.action("12:00", ["5h"], "codex", state).action, "observe")
        now = stamp("12:15")
        fixed = group(stamp("12:00"), ["5h"])
        self.assertEqual(
            decide("codex", fixed, Config(), [], state, now).action, "wait"
        )
        self.assertEqual(self.action("12:15", ["5h"], "codex", state).action, "trigger")

    def test_early_provider_reset(self):
        now = stamp("12:00")
        state = State()
        active = group(now, remaining=0.99948)
        self.assertEqual(decide("agy", active, Config(), [], state, now).action, "wait")
        self.assertEqual(
            decide("agy", group(now + 900), Config(), [], state, now + 900).action,
            "trigger",
        )


class Cycle(unittest.IsolatedAsyncioTestCase):
    async def test_provider_target_override_in_preview(self):
        shared = Target(time="10:00", desired_remaining="2h", hold_before="3h")
        custom = Target(
            provider="agy", time="12:00", desired_remaining="2", hold_before="3"
        )
        now = stamp("06:30")
        expired = Snapshot(groups=[group(now - 18001, windows=("5h",))])
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("ttide.cli.time.time", return_value=now),
            patch.object(providers, "agy", AsyncMock(return_value=expired)),
            patch.object(providers, "codex", AsyncMock(return_value=expired)),
            patch.object(providers, "trigger", AsyncMock()) as trigger,
        ):
            for targets, agy_start, agy_end in (
                ([shared], "07:00", "12:00"),
                ([shared, custom], "09:00", "14:00"),
            ):
                report = await cycle(Config(targets=targets), Path(tmp), False)
                self.assertFalse(report.warnings)
                for name, start, end in (
                    ("agy", agy_start, agy_end),
                    ("codex", "07:00", "12:00"),
                ):
                    window = report.planned_windows[name]
                    self.assertEqual(window.start.timestamp(), stamp(start))
                    self.assertEqual(window.end.timestamp(), stamp(end))
                    decision = report.decisions[f"{name}/one"]
                    self.assertEqual(decision.action, "wait")
                    self.assertEqual(decision.next_check, window.start)
            trigger.assert_not_awaited()

    async def test_repeated_tick_and_dry_run(self):
        now = stamp("12:00")
        snapshot = Snapshot(groups=[group(now)])
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("ttide.cli.time.time", return_value=now),
            patch.object(providers, "agy", AsyncMock(return_value=snapshot)),
            patch.object(
                providers, "codex", AsyncMock(side_effect=RuntimeError("offline"))
            ),
            patch.object(providers, "trigger", AsyncMock()) as trigger,
        ):
            directory = Path(tmp)
            report = await cycle(Config(), directory, False)
            self.assertEqual(report.decisions["agy/one"].action, "trigger")
            self.assertFalse(list(directory.iterdir()))
            trigger.assert_not_awaited()
            await cycle(Config(), directory, True)
            report = await cycle(Config(), directory, True)
            self.assertEqual(report.decisions["agy/one"].action, "wait")
            self.assertIn("codex", report.errors)
            trigger.assert_awaited_once()

    async def test_agy_json_and_group_selection(self):
        usage = """{"command":{"data":{"groups":[{"name":"example","description":
        "Models within this group: Flash","buckets":[{"id":"w","window":"weekly",
        "remaining_fraction":0.99948,"reset_time":"2026-12-01T08:00:00Z"}]}]}}}"""
        with patch.object(
            providers,
            "run",
            AsyncMock(
                side_effect=[usage, "other-low Other (Low)\nflash-low Flash (Low)"]
            ),
        ):
            result = await providers.agy("agy", ["*-low"])
        self.assertEqual(result.groups[0].model, "flash-low")
        self.assertEqual(result.groups[0].buckets[0].remaining_fraction, 0.99948)

    async def test_agy_preview_keeps_quota_when_resets_are_missing(self):
        gemini_bucket = {
            "id": "gemini-5h",
            "window": "5h",
            "remaining_fraction": 0.75,
            "reset_time": "2026-11-27T15:00:00Z",
        }
        claude_buckets = [
            {"id": "3p-weekly", "window": "weekly", "remaining_fraction": 1},
            {"id": "3p-5h", "window": "5h", "remaining_fraction": 1, "reset_time": None},
        ]
        groups = [
            {
                "name": "Gemini Models",
                "description": (
                    "Models within this group: Gemini Neon, Gemini Hydrogen, Gemini Helium"
                ),
                "buckets": [gemini_bucket],
            },
            {
                "name": "Claude and GPT models",
                "description": "Models within this group: Claude Sonnet 5.5",
                "buckets": claude_buckets,
            },
        ]
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("ttide.cli.time.time", return_value=stamp("12:00")),
            patch.object(providers, "run", AsyncMock()) as run,
            patch.object(
                providers, "codex", AsyncMock(return_value=Snapshot(groups=[]))
            ),
            patch.object(providers, "trigger", AsyncMock()) as trigger,
        ):
            base_catalog = [
                "gemini-4-neon-low Gemini Neon (Low)",
                "claude-sonnet-5-5-low Claude Sonnet 5.5 (Low)",
            ]
            hydrogen = "gemini-4-hydrogen-low Gemini Hydrogen (Low)"
            helium = "gemini-helium-low Gemini Helium (Low)"
            cases = [
                (
                    [*base_catalog, hydrogen, helium],
                    LEGACY_AGY_PREFERENCES,
                    "gemini-helium-low",
                ),
                ([*base_catalog, hydrogen], None, "gemini-4-hydrogen-low"),
                (base_catalog, None, None),
                (
                    [*base_catalog, hydrogen, helium],
                    ["gemini-4-neon-low"],
                    "gemini-4-neon-low",
                ),
            ]
            for catalog, patterns, expected_model in cases:
                with self.subTest(expected_model=expected_model):
                    config = (
                        Config(preferences={"agy": patterns})
                        if patterns is not None
                        else Config()
                    )
                    run.side_effect = [
                        json.dumps({"command": {"data": {"groups": groups}}}),
                        "\n".join(catalog),
                    ]
                    report = await cycle(config, Path(tmp), False)
                    self.assertFalse(report.errors)
                    snapshot = report.model_dump(mode="json")["providers"]["agy"]
                    gemini, claude = snapshot["groups"]
                    self.assertEqual(gemini["model"], expected_model)
                    self.assertEqual(gemini["buckets"], [gemini_bucket])
                    self.assertEqual(
                        claude["buckets"], [dict(b, reset_time=None) for b in claude_buckets]
                    )
                    if patterns != ["gemini-4-neon-low"]:
                        self.assertEqual(claude["model"], "claude-sonnet-5-5-low")
                        self.assertEqual(
                            report.decisions["agy/Claude and GPT models"].action, "trigger"
                        )

            claude_buckets[1]["remaining_fraction"] = 0.5
            run.side_effect = [
                json.dumps({"command": {"data": {"groups": groups}}}),
                "\n".join([*base_catalog, helium]),
            ]
            report = await cycle(Config(), Path(tmp), False)
            self.assertEqual(report.decisions["agy/Claude and GPT models"].action, "observe")
            trigger.assert_not_awaited()

    async def test_interactive_auth_prompt_stops_quota_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "agy"
            binary.write_text(
                "#!/bin/sh\n"
                "echo 'Authentication required. Please visit the URL to log in:' >&2\n"
                "exec sleep 30\n"
            )
            binary.chmod(0o755)
            with self.assertRaisesRegex(RuntimeError, "Sign in to Antigravity"):
                await asyncio.wait_for(providers.agy(str(binary), ["*"]), 2)

    async def test_single_turn_commands(self):
        for provider in ("agy", "codex"):
            with patch.object(providers, "run", AsyncMock()) as run:
                await providers.trigger(provider, provider, "small")
                args = run.await_args.args[0]
                self.assertIn("Reply only with OK", args)
                self.assertIn("small", args)
                self.assertIn(
                    "--disable-slash-commands" if provider == "agy" else "--ephemeral",
                    args,
                )
                self.assertIn(
                    "--mode" if provider == "agy" else "--ignore-user-config", args
                )
                self.assertFalse(Path(run.await_args.kwargs["cwd"]).exists())


class CliWorkflow(unittest.TestCase):
    def test_local_providers_and_daemon(self):
        import os
        import subprocess
        import sys
        import time

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            agy = root / "agy"
            agy.write_text("""#!/bin/sh
case "$1:$2" in
  models:) echo 'tiny-low Tiny (Low)' ;;
  -p:/usage) echo '{"command":{"data":{"groups":[{"name":"tiny","description":"Models within this group: Tiny","buckets":[{"id":"weekly","window":"weekly","remaining_fraction":1,"reset_time":"2099-01-01T00:00:00Z"}]}]}}}' ;;
  *) echo trigger >> "$CALLS" ;;
esac
""")
            agy.chmod(0o755)
            codex = root / "codex"
            codex.write_text("""#!/bin/sh
while read -r line; do
case "$line" in
  *'"initialize"'*) echo '{"id":1,"result":{}}' ;;
  *'account/read'*) echo '{"id":0,"result":{"account":{"type":"chatgpt"}}}' ;;
  *'account/rateLimits/read'*) echo '{"id":2,"result":{"rateLimits":{"primary":{"windowDurationMins":300,"resetsAt":4070908800,"usedPercent":5}},"rateLimitResetCredits":{"availableCount":0,"credits":[]}}}' ;;
  *'model/list'*) echo '{"id":3,"result":{"data":[{"model":"tiny","supportedReasoningEfforts":[{"reasoningEffort":"low"}]}]}}' ;;
esac
done
""")
            codex.chmod(0o755)
            config = root / "config.toml"
            config.write_text(f'[paths]\nagy_bin="{agy}"\ncodex_bin="{codex}"\n')
            cli = [
                str(Path(sys.executable).with_name("ttide")),
                "--config",
                str(config),
            ]
            calls = root / "calls"
            env = dict(os.environ, XDG_STATE_HOME=tmp, CALLS=str(calls))
            for args in (["status", "--json"], ["tick", "--dry-run", "--json"]):
                result = subprocess.run(
                    cli + args, env=env, check=True, capture_output=True, timeout=10
                )
                from ttide.models import Report

                report = Report.model_validate_json(result.stdout)
                self.assertEqual(report.decisions["agy/tiny"].action, "trigger")
                self.assertEqual(report.decisions["codex/codex"].action, "wait")
            self.assertFalse(calls.exists())
            with subprocess.Popen(
                cli + ["daemon"], env=env, stdout=subprocess.DEVNULL
            ) as daemon:
                try:
                    end = time.monotonic() + 5
                    while not calls.exists() and time.monotonic() < end:
                        time.sleep(0.05)
                    self.assertTrue(calls.exists())
                    subprocess.run(
                        cli + ["tick"],
                        env=env,
                        check=True,
                        capture_output=True,
                        timeout=5,
                    )
                    self.assertEqual(calls.read_text(), "trigger\n")
                    self.assertIsNone(daemon.poll())
                finally:
                    daemon.terminate()
