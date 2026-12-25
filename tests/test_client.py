"""Tests for the Modbus client."""

import asyncio
import time

import pytest

from custom_components.herz_firematic.client import (
    HerzClient,
    HerzConnectionError,
    HerzModbusError,
    HerzResponseError,
    _blocks,
)

from .fake_boiler import FakeBoiler


def test_blocks() -> None:
    """Addresses are grouped without gaps and limited in size."""
    assert list(_blocks([])) == []
    assert list(_blocks([40004, 40000, 40002, 40010])) == [(40000, 3), (40010, 1)]
    assert list(_blocks(range(40000, 40100, 2))) == [(40000, 40), (40080, 10)]


async def test_read(boiler: FakeBoiler) -> None:
    """Values, negative numbers, missing and unknown addresses are handled."""
    boiler.values[40016] = -52
    client = HerzClient("127.0.0.1", boiler.port, 1)
    assert await client.read([40000, 40002, 40016, 40044, 41010, 40912]) == {
        40000: 787,
        40002: 850,
        40016: -52,
        40044: 109764,
        41010: None,
    }
    assert {function for function, _, _ in boiler.requests} == {3}


async def test_block_with_unknown_address(boiler: FakeBoiler) -> None:
    """A rejected block is read value by value, but only once."""
    del boiler.values[40016]
    client = HerzClient("127.0.0.1", boiler.port, 1)
    wanted = [40010, 40012, 40014, 40016]
    expected = {40010: 620, 40012: 1376, 40014: 5206}
    started = time.monotonic()
    assert await client.read(wanted) == expected
    assert time.monotonic() - started < 0.9  # no waiting for the missing 3 bytes
    assert len(boiler.requests) == 5
    boiler.requests.clear()
    assert await client.read(wanted) == expected
    assert boiler.requests == [(3, 40010, 6)]


async def test_temporary_rejection(boiler: FakeBoiler) -> None:
    """Addresses that worked before, or that are all rejected, are read again."""
    client = HerzClient("127.0.0.1", boiler.port, 1)
    boiler.exception_code = 2
    assert await client.read([40000, 40002]) == {}
    boiler.exception_code = None
    assert await client.read([40000, 40002]) == {40000: 787, 40002: 850}
    boiler.address_errors = {40002: 2}
    assert await client.read([40000, 40002]) == {40000: 787}
    boiler.address_errors = {}
    assert await client.read([40000, 40002]) == {40000: 787, 40002: 850}


async def test_failing_address(boiler: FakeBoiler) -> None:
    """One address with a device failure does not affect the others."""
    boiler.address_errors = {40002: 4}
    client = HerzClient("127.0.0.1", boiler.port, 1)
    assert await client.read([40000, 40002]) == {40000: 787}
    boiler.address_errors = {}
    assert await client.read([40000, 40002]) == {40000: 787, 40002: 850}


async def test_modbus_error(boiler: FakeBoiler) -> None:
    """Other exceptions do not mark an address as unknown."""
    client = HerzClient("127.0.0.1", boiler.port, 1)
    boiler.exception_code = 6
    with pytest.raises(HerzModbusError):
        await client.read([40000])
    boiler.exception_code = None
    assert await client.read([40000]) == {40000: 787}


async def test_unexpected_response(boiler: FakeBoiler) -> None:
    """A response that does not match is rejected."""
    boiler.garbage = True
    with pytest.raises(HerzResponseError):
        await HerzClient("127.0.0.1", boiler.port, 1).read([40000])


async def test_total_timeout(
    boiler: FakeBoiler, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A read ends even if every single answer is in time."""
    monkeypatch.setattr("custom_components.herz_firematic.client.READ_TIMEOUT", 0.2)
    boiler.silent = True
    with pytest.raises(HerzConnectionError):
        await HerzClient("127.0.0.1", boiler.port, 1).read([40000])


async def test_parallel_reads(boiler: FakeBoiler) -> None:
    """Reads of the same client do not disturb each other."""
    client = HerzClient("127.0.0.1", boiler.port, 1)
    results = await asyncio.gather(*(client.read([40000 + 2 * i]) for i in range(8)))
    assert [list(result) for result in results] == [[40000 + 2 * i] for i in range(8)]


async def test_invalid_host(boiler: FakeBoiler) -> None:
    """A host that is not a valid name is reported as a connection error."""
    with pytest.raises(HerzConnectionError):
        await HerzClient("bad\0host", boiler.port, 1).read([40000])


async def test_no_connection(boiler: FakeBoiler) -> None:
    """Timeouts, dropped and refused connections are reported the same way."""
    boiler.silent = True
    with pytest.raises(HerzConnectionError):
        await HerzClient("127.0.0.1", boiler.port, 1, 0.2).read([40000])
    with pytest.raises(HerzConnectionError):
        await HerzClient("127.0.0.1", boiler.port, 1).read([40000])
    await boiler.stop()
    with pytest.raises(HerzConnectionError):
        await HerzClient("127.0.0.1", boiler.port, 1).read([40000])
