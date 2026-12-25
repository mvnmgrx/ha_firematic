"""Minimal read-only Modbus TCP client for the Herz T-CONTROL.

A general purpose Modbus library is not used because of three quirks:

* Every value is a signed 32 bit integer in two registers. Reading a single
  register is rejected.
* Exception responses announce a length of 6 but carry only 3 bytes. A client
  that trusts the header waits until it times out.
* The controller drops a connection after about one second without a request,
  so each poll opens its own connection.

The client only implements function code 3 and cannot write to the boiler.
"""

import asyncio
from collections.abc import Iterable, Iterator
import struct

READ_HOLDING_REGISTERS = 3
EXCEPTION_FLAG = 0x80
ILLEGAL_DATA_ADDRESS = 2
ILLEGAL_DATA_VALUE = 3
DEVICE_FAILURE = 4

REGISTERS_PER_VALUE = 2
MAX_VALUES_PER_REQUEST = 40
# Limit for a whole read in seconds. Reading all module slots takes about 4 seconds.
READ_TIMEOUT = 30
# No sensor connected, and no measurement at the moment (O2 without fire)
NOT_AVAILABLE = (-333333, -9999)


class HerzError(Exception):
    """Base error of the client."""


class HerzConnectionError(HerzError):
    """The controller cannot be reached or closed the connection."""


class HerzResponseError(HerzError):
    """The controller sent something unexpected."""


class HerzModbusError(HerzError):
    """The controller answered with a Modbus exception."""

    def __init__(self, code: int) -> None:
        """Initialize the error."""
        super().__init__(f"Modbus exception {code}")
        self.code = code


def _blocks(addresses: Iterable[int]) -> Iterator[tuple[int, int]]:
    """Group addresses into (start, number of values) without gaps."""
    start: int | None = None
    count = 0
    for address in sorted(set(addresses)):
        if (
            start is not None
            and address == start + count * REGISTERS_PER_VALUE
            and count < MAX_VALUES_PER_REQUEST
        ):
            count += 1
            continue
        if start is not None:
            yield start, count
        start, count = address, 1
    if start is not None:
        yield start, count


class HerzClient:
    """Read values from a T-CONTROL."""

    def __init__(
        self, host: str, port: int, unit_id: int, request_timeout: float = 5
    ) -> None:
        """Initialize the client."""
        self._host = host
        self._port = port
        self._unit_id = unit_id
        self._timeout = request_timeout
        self._lock = asyncio.Lock()
        self._transaction_id = 0
        self._supported: set[int] = set()
        self._unsupported: set[int] = set()

    async def read(self, addresses: Iterable[int]) -> dict[int, int | None]:
        """Return the raw values by address.

        Addresses the controller does not know are missing from the result.
        The value is None if the controller reports it as not available.
        """
        wanted = set(addresses) - self._unsupported
        async with self._lock:
            try:
                async with asyncio.timeout(READ_TIMEOUT):
                    result, unknown = await self._read_all(wanted)
            except TimeoutError as err:
                raise HerzConnectionError("Timeout") from err
            except (OSError, EOFError, ValueError) as err:
                # ValueError: the host is not a valid name
                raise HerzConnectionError(str(err) or type(err).__name__) from err
        # Remember unknown addresses, but not if the controller rejects everything or
        # an address that worked before. That is a temporary problem.
        self._supported |= result.keys()
        if result:
            self._unsupported |= unknown - self._supported
        return result

    async def _read_all(
        self, addresses: set[int]
    ) -> tuple[dict[int, int | None], set[int]]:
        """Return the values and the unknown addresses."""
        result: dict[int, int | None] = {}
        unknown: set[int] = set()
        async with asyncio.timeout(self._timeout):
            reader, writer = await asyncio.open_connection(self._host, self._port)
        try:
            for start, count in _blocks(addresses):
                result |= await self._read_block(reader, writer, start, count, unknown)
        finally:
            writer.close()
        return result, unknown

    async def _read_block(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        start: int,
        count: int,
        unknown: set[int],
    ) -> dict[int, int | None]:
        """Read a block, value by value if the controller rejects it as a whole."""
        try:
            values = await self._request(reader, writer, start, count)
        except HerzModbusError as err:
            if err.code not in (
                ILLEGAL_DATA_ADDRESS,
                ILLEGAL_DATA_VALUE,
                DEVICE_FAILURE,
            ):
                raise
            if count == 1:
                if err.code != DEVICE_FAILURE:
                    unknown.add(start)
                return {}
            result: dict[int, int | None] = {}
            for index in range(count):
                result.update(
                    await self._read_block(
                        reader,
                        writer,
                        start + index * REGISTERS_PER_VALUE,
                        1,
                        unknown,
                    )
                )
            return result
        return {
            start + index * REGISTERS_PER_VALUE: None
            if value in NOT_AVAILABLE
            else value
            for index, value in enumerate(values)
        }

    async def _request(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        start: int,
        count: int,
    ) -> tuple[int, ...]:
        """Send one read request and return the 32 bit values."""
        self._transaction_id = self._transaction_id % 0xFFFF + 1
        writer.write(
            struct.pack(
                ">HHHBBHH",
                self._transaction_id,
                0,
                6,
                self._unit_id,
                READ_HOLDING_REGISTERS,
                start,
                count * REGISTERS_PER_VALUE,
            )
        )
        async with asyncio.timeout(self._timeout):
            await writer.drain()
            # The length field is wrong in exception responses, so ignore it.
            # The last byte is the exception code or the number of data bytes.
            transaction_id, protocol, _, _, function, last = struct.unpack(
                ">HHHBBB", await reader.readexactly(9)
            )
            if transaction_id != self._transaction_id or protocol != 0:
                raise HerzResponseError("Response does not match the request")
            if function == READ_HOLDING_REGISTERS | EXCEPTION_FLAG:
                raise HerzModbusError(last)
            if function != READ_HOLDING_REGISTERS or last != count * 4:
                raise HerzResponseError("Unexpected response")
            return struct.unpack(f">{count}i", await reader.readexactly(last))
