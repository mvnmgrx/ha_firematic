"""A Modbus TCP server that behaves like a T-CONTROL, including its quirks."""

import asyncio
import contextlib
import struct

IDLE_TIMEOUT = 1

# Raw values read from a running firematic 20-60.
VALUES = {
    40000: 787,
    40002: 850,
    40004: 7,
    40006: 1000,
    40008: 666,
    40010: 620,
    40012: 1376,
    40014: 5206,
    40016: 179,
    40018: 340,
    40020: 620,
    40022: 572,
    40024: 575,
    40026: 82,
    40028: 80,
    40030: 121,
    40032: 123,
    40034: 64,
    40036: 204,
    40038: 5,
    40040: 246,
    40044: 109764,
    40046: 56218,
    40048: 642,
    40050: 30777,
    40052: 197401,
    40054: 428971,
    40076: 170,
    40078: 101,
    # Slot 0, buffer tank
    41000: 8,
    41002: 776,
    41004: 720,
    41006: 138,
    41008: 780,
    41010: -333333,
    41012: 4,
    41014: 850,
    41016: 650,
    41018: 132,
    41020: 800,
    41022: 0,
    # Slot 1, empty
    41040: 2,
    41042: -333333,
    41044: -333333,
    # Slot 2, heating circuit
    41080: 10,
    41082: 758,
    41084: 421,
    # Slot 7, made up
    41280: 10,
    41282: 401,
    41284: -333333,
}


class FakeBoiler:
    """Serve 32 bit values on 127.0.0.1."""

    def __init__(self) -> None:
        """Initialize the server."""
        self.values = dict(VALUES)
        self.requests: list[tuple[int, int, int]] = []
        self.exception_code: int | None = None
        self.address_errors: dict[int, int] = {}
        self.garbage = False
        self.silent = False
        self.port = 0
        self._server: asyncio.Server | None = None

    async def start(self) -> None:
        """Start listening."""
        self._server = await asyncio.start_server(self._serve, "127.0.0.1", self.port)
        self.port = self._server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        """Stop listening."""
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            self._server = None

    async def _serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        with contextlib.suppress(TimeoutError, EOFError, OSError):
            while True:
                async with asyncio.timeout(IDLE_TIMEOUT):
                    request = await reader.readexactly(12)
                if self.silent:
                    await asyncio.sleep(IDLE_TIMEOUT)
                    break
                writer.write(self._answer(request))
                await writer.drain()
        writer.close()

    def _answer(self, request: bytes) -> bytes:
        transaction, _, _, unit, function, start, registers = struct.unpack(
            ">HHHBBHH", request
        )
        self.requests.append((function, start, registers))
        if self.garbage:
            return struct.pack(">HHHBBB", transaction ^ 1, 0, 3, unit, function, 0)
        code = self.exception_code
        addresses = range(start, start + registers, 2)
        if code is None:
            code = next(
                (c for a, c in self.address_errors.items() if a in addresses), None
            )
        if code is None:
            if start not in self.values:
                code = 2
            elif registers % 2 or any(a not in self.values for a in addresses):
                code = 3
        if code is not None:
            # The real controller announces 6 bytes here but sends only 3.
            return struct.pack(">HHHBBB", transaction, 0, 6, unit, function | 128, code)
        data = b"".join(struct.pack(">i", self.values[a]) for a in addresses)
        return (
            struct.pack(
                ">HHHBBB", transaction, 0, 3 + len(data), unit, function, len(data)
            )
            + data
        )
