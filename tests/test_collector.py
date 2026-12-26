"""Tests for inventory collection."""
import socket
from types import SimpleNamespace

import psutil
import pytest

from techinspect.collector import (
    collect_cpu_info,
    collect_disks,
    collect_inventory,
    collect_memory_info,
    collect_network,
    collect_system_info,
)


def test_system_info_has_hostname() -> None:
    assert collect_system_info().hostname


def test_cpu_info_has_logical_cores() -> None:
    result = collect_cpu_info()
    assert result.logical_cores >= 1


def test_memory_values_are_valid() -> None:
    result = collect_memory_info()
    assert result.total_bytes > 0
    assert 0 <= result.percent_used <= 100


def test_disk_collection_returns_list() -> None:
    assert isinstance(collect_disks(), list)


def test_network_collection_returns_list() -> None:
    assert isinstance(collect_network(), list)


def test_complete_inventory() -> None:
    result = collect_inventory()
    data = result.to_dict()
    assert data["system"]["hostname"]
    assert data["cpu"]["logical_cores"] >= 1
    assert data["memory"]["total_bytes"] > 0
    assert isinstance(data["disks"], list)
    assert isinstance(data["network"], list)
    assert result.collected_at


def test_disk_collection_skips_inaccessible_partition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    partition = SimpleNamespace(
        device="test:",
        mountpoint="Z:\\",
        fstype="NTFS",
    )
    monkeypatch.setattr(psutil, "disk_partitions", lambda all=False: [partition])

    def denied(path: str) -> None:
        raise PermissionError("Access denied")

    monkeypatch.setattr(psutil, "disk_usage", denied)
    assert collect_disks() == []


def test_network_collection_includes_mac_addresses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entries = [
        SimpleNamespace(family=socket.AF_INET, address="192.168.1.10"),
        SimpleNamespace(
            family=SimpleNamespace(name="AF_LINK"),
            address="00:11:22:33:44:55",
        ),
    ]
    monkeypatch.setattr(psutil, "net_if_addrs", lambda: {"Ethernet": entries})

    result = collect_network()

    assert result[0].addresses == ["192.168.1.10"]
    assert result[0].mac_addresses == ["00:11:22:33:44:55"]

def test_disk_collection_skips_duplicate_mountpoints(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    partition = SimpleNamespace(
        device="test:",
        mountpoint="Z:\\",
        fstype="NTFS",
    )
    monkeypatch.setattr(
        psutil,
        "disk_partitions",
        lambda all=False: [partition, partition],
    )
    calls = []

    def fake_disk_usage(path: str) -> SimpleNamespace:
        calls.append(path)
        return SimpleNamespace(total=100, used=50, free=50, percent=50.0)

    monkeypatch.setattr(psutil, "disk_usage", fake_disk_usage)

    result = collect_disks()

    assert len(result) == 1
    assert calls == ["Z:\\"]


def test_inventory_records_windows_collection_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("techinspect.collector.platform.system", lambda: "Windows")

    def fail_collection() -> None:
        raise RuntimeError("CIM access denied")

    monkeypatch.setattr(
        "techinspect.collector.collect_windows_hardware",
        fail_collection,
    )

    result = collect_inventory()

    assert result.windows_hardware is None
    assert result.windows_hardware_error == "CIM access denied"