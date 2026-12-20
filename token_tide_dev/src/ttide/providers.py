import asyncio
import fnmatch
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel, Field

from .config import AGY_GEMINI_MODELS, DEFAULT_AGY_PREFERENCES
from .models import Bucket, Credits, Group, Snapshot


async def run(args, cwd=None, timeout=30, *, detect_login=False):
    proc = await asyncio.create_subprocess_exec(
        *args,
        cwd=cwd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE if detect_login else asyncio.subprocess.DEVNULL,
        stdin=asyncio.subprocess.DEVNULL,
    )

    async def read_errors():
        if detect_login:
            async for line in proc.stderr:
                if line.startswith(b"Authentication required."):
                    raise RuntimeError("Sign in to Antigravity")

    try:
        async with asyncio.timeout(timeout):
            output, _ = await asyncio.gather(proc.stdout.read(), read_errors())
            await proc.wait()
        if proc.returncode:
            raise RuntimeError(f"{Path(args[0]).name} exited with {proc.returncode}")
        return output.decode()
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()


def choose(models, patterns):
    return next(
        (m for p in patterns for m in models if fnmatch.fnmatchcase(m, p)), None
    )


class UsageGroup(BaseModel):
    name: str
    description: str
    buckets: list[Bucket]


class UsageData(BaseModel):
    groups: list[UsageGroup]


class Command(BaseModel):
    data: UsageData


class Usage(BaseModel):
    command: Command


async def agy(binary, patterns):
    data = Usage.model_validate_json(
        await run(
            [binary, "-p", "/usage", "--output-format", "json"], detect_login=True
        )
    )
    catalog = []
    for line in (await run([binary, "models"])).splitlines():
        parts = line.strip().split(maxsplit=1)
        if len(parts) == 2:
            base = re.sub(
                r" \((Low|Medium|High|XHigh)\)$", "", parts[1], flags=re.IGNORECASE
            )
            catalog.append((parts[0], base.casefold()))
    groups = []
    uses_defaults = tuple(patterns) == DEFAULT_AGY_PREFERENCES
    for group in data.command.data.groups:
        names = {
            n.strip().casefold() for n in group.description.partition(":")[2].split(",")
        }
        group_patterns = (
            AGY_GEMINI_MODELS
            if uses_defaults and group.name.casefold() == "gemini models"
            else patterns
        )
        model = choose([m for m, name in catalog if name in names], group_patterns)
        groups.append(Group(name=group.name, model=model, buckets=group.buckets))
    return Snapshot(groups=groups)


class Rpc(BaseModel):
    jsonrpc: str = "2.0"
    method: str | None = None
    id: int | None = None
    params: dict | None = None
    result: dict | None = None
    error: dict | None = None


class Window(BaseModel):
    windowDurationMins: int
    usedPercent: int = Field(ge=0, le=100)
    resetsAt: int


class Limit(BaseModel):
    limitId: str | None = None
    normalModelSlug: str | None = None
    primary: Window | None = None
    secondary: Window | None = None


class Limits(BaseModel):
    rateLimits: Limit
    rateLimitsByLimitId: dict[str, Limit] | None = None
    rateLimitResetCredits: Credits | None = None


class Effort(BaseModel):
    reasoningEffort: str


class Model(BaseModel):
    model: str
    supportedReasoningEfforts: list[Effort]


class Catalog(BaseModel):
    data: list[Model]
    nextCursor: str | None = None


async def codex(binary, patterns):
    # Stdio is the default app-server transport.
    proc = await asyncio.create_subprocess_exec(
        binary,
        "app-server",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=8 * 1024 * 1024,
    )

    async def send(message):
        proc.stdin.write((message.model_dump_json(exclude_unset=True) + "\n").encode())
        await proc.stdin.drain()

    async def request(number, method, params):
        await send(Rpc(jsonrpc="2.0", id=number, method=method, params=params))
        while line := await proc.stdout.readline():
            reply = Rpc.model_validate_json(line)
            if reply.id == number:
                if reply.result is None:
                    raise RuntimeError(f"{method} failed")
                return reply.result
        raise RuntimeError("Codex closed its status connection")

    try:
        async with asyncio.timeout(30):
            await request(
                1,
                "initialize",
                {"clientInfo": {"name": "ttide", "version": "0.1"}, "capabilities": {}},
            )
            await send(Rpc(jsonrpc="2.0", method="initialized"))
            account = await request(0, "account/read", {"refreshToken": False})
            if account.get("account") is None:
                raise RuntimeError("Sign in to Codex")
            limits = Limits.model_validate(
                await request(2, "account/rateLimits/read", None)
            )
            models = []
            params = {}
            number = 3
            while True:
                page = Catalog.model_validate(
                    await request(number, "model/list", params)
                )
                models.extend(
                    m.model
                    for m in page.data
                    if any(
                        e.reasoningEffort == "low" for e in m.supportedReasoningEfforts
                    )
                )
                if not page.nextCursor:
                    break
                params = {"cursor": page.nextCursor}
                number += 1
    finally:
        if proc.returncode is None:
            proc.kill()
        await proc.wait()
    primary = limits.rateLimits.limitId or "codex"
    by_id = {primary: limits.rateLimits, **(limits.rateLimitsByLimitId or {})}
    groups = []
    for key, limit in by_id.items():
        candidates = models if key == primary else []
        if limit.normalModelSlug:
            candidates = [m for m in models if m == limit.normalModelSlug]
        buckets = []
        for w in (limit.primary, limit.secondary):
            if w and w.windowDurationMins in (300, 10080):
                window = "5h" if w.windowDurationMins == 300 else "weekly"
                buckets.append(
                    Bucket(
                        id=f"{key}/{window}",
                        window=window,
                        remaining_fraction=1 - w.usedPercent / 100,
                        reset_time=w.resetsAt,
                    )
                )
        if buckets:
            groups.append(
                Group(name=key, model=choose(candidates, patterns), buckets=buckets)
            )
    return Snapshot(groups=groups, credits=limits.rateLimitResetCredits)


async def trigger(provider, binary, model):
    prompt = "Reply only with OK"
    with TemporaryDirectory() as directory:
        if provider == "agy":
            args = [
                binary,
                "-p",
                prompt,
                "--model",
                model,
                "--mode",
                "plan",
                "--disable-slash-commands",
            ]
        else:
            args = [
                binary,
                "exec",
                "--ignore-user-config",
                "--ephemeral",
                "--skip-git-repo-check",
                "-C",
                directory,
                "-c",
                "mcp_servers={}",
                "-m",
                model,
                "-c",
                'model_reasoning_effort="low"',
                prompt,
            ]
        await run(args, cwd=directory, timeout=120)
