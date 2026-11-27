"""Read Supervisor options and run the standard ttide CLI loop."""

import asyncio
import sys
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from ttide.cli import error_text, execute
from ttide.config import Config


class Options(Config):
    mode: Literal["setup", "run"] = "setup"


def main(command):
    options = Options.model_validate_json(Path("/data/options.json").read_bytes())
    if command == "mode":
        print(options.mode)
        return 0
    if command not in {"status", "dry-run", "daemon"}:
        raise ValueError("Unknown add-on command")
    dry_run = command == "dry-run"
    return asyncio.run(
        execute(options, "tick" if dry_run else command, dry_run=dry_run)
    )


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1]))
    except (OSError, ValidationError) as exc:
        sys.exit(error_text(exc))
