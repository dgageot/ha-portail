"""Client of the board that drives the gate. It does not depend on Home Assistant."""

from __future__ import annotations

import asyncio
import random
import time

import aiohttp

STATES = {"opening", "closing", "open", "closed", "partial", "unknown"}
PAUSE = 0.15  # the board has few connections: leave it time to free one


class PortailError(Exception):
    """The board cannot be reached, or its answer is not the one of a gate."""


class InvalidCode(PortailError):
    """The board refused the code."""


class Refused(PortailError):
    """The board answered, and refused the order."""


class PortailClient:
    """Sends orders and reads the state."""

    def __init__(self, session: aiohttp.ClientSession, host: str, code: str) -> None:
        self._session = session
        self._base = f"http://{host}"
        self._code = code
        self._order = 0

    async def _request(
        self, method: str, path: str, headers: dict[str, str] | None = None
    ) -> tuple[int, str]:
        # A connection kept open would take one of the four of the board.
        async with self._session.request(
            method,
            self._base + path,
            headers={"Connection": "close", **(headers or {})},
            timeout=aiohttp.ClientTimeout(total=1.5),
            allow_redirects=False,
        ) as response:
            return response.status, await response.text()

    async def state(self) -> str:
        """Read what the gate does, or where it last stopped."""
        for attempt in range(5):
            if attempt:
                await asyncio.sleep(PAUSE)
            try:
                status, body = await self._request("GET", "/state")
            except (aiohttp.ClientError, TimeoutError, UnicodeDecodeError):
                continue
            if status == 200 and body in STATES:
                return body
            raise PortailError("unexpected answer")
        raise PortailError("unreachable")

    async def check_code(self) -> None:
        """Check the code. Nothing moves."""
        await self._send("/code", 3)

    async def order(self, path: str) -> None:
        """Send an order. A newer one, such as a stop, ends its repetition."""
        self._order += 1
        await self._send(path, 5 if path == "/stop" else 2, self._order)

    async def _send(self, path: str, patience: float, order: int | None = None) -> None:
        """Repeat a request until it is answered.

        Its number keeps the board from running it twice when an answer is lost.
        """
        headers = {
            "X-Code": self._code,
            "X-Press": str(random.randint(1, 0xFFFFFFFF)),
        }
        end = time.monotonic() + patience
        while True:
            try:
                status, body = await self._request("POST", path, headers)
            except (aiohttp.ClientError, TimeoutError, UnicodeDecodeError) as err:
                if order is not None and order != self._order:
                    return
                if time.monotonic() > end:
                    raise PortailError("unreachable") from err
                await asyncio.sleep(PAUSE)
                if order is not None and order != self._order:
                    return
                continue
            if status == 200:
                return
            if status == 403:
                raise InvalidCode(body)
            raise Refused(body)
