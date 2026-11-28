"""Advertise the read-only status endpoint to Supervisor."""

import asyncio
import json
import logging
import os
import socket
from urllib.request import Request, urlopen
from uuid import UUID


def register():
    host = socket.gethostname().replace("_", "-").lower()
    request = Request(
        "http://supervisor/discovery",
        data=json.dumps({
            "service": "token_tide",
            "config": {"host": host, "port": 8100},
        }).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['SUPERVISOR_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    with urlopen(request, timeout=5) as response:
        return UUID(json.load(response)["data"]["uuid"]).hex


async def announce():
    while True:
        try:
            return await asyncio.to_thread(register)
        except (OSError, KeyError, ValueError) as exc:
            logging.warning("Discovery unavailable (%s); retry in 60 seconds", type(exc).__name__)
            await asyncio.sleep(60)
