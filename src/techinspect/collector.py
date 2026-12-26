"""Read-only system and hardware inventory collector."""
import platform
import socket
import sys
from datetime import UTC, datetime
from typing import Any

import psutil

from techinspect.models import (
    CpuInfo,
    DiskInfo,
    Inventory,
    MemoryInfo,
    NetworkInfo,
    SystemInfo,
)
from techinspect.windows_inventory import collect_windows_hardware


def collect_system_info() -> SystemInfo:
    """Collect operating system and host information."""
    return SystemInfo(
        hostname=socket.gethostname(),
        operating_system=platform.system(),
        os_version=platform.version(),
        architecture=platform.machine(),
        processor=platform.processor() or "Unknown",
        python_version=sys.version.split()[0],
    )


def collect_cpu_info() -> CpuInfo:
    """Collect processor information."""
    frequency = psutil.cpu_freq()
    return CpuInfo(
        physical_cores=psutil.cpu_count(logical=False),
        logical_cores=psutil.cpu_count(logical=True) or 0,
        current_frequency_mhz=(
            round(frequency.current, 2) if frequency is not None else None
        ),
    )


def collect_memory_info() -> MemoryInfo:
    """Collect physical memory information."""
    memory = psutil.virtual_memory()
    return MemoryInfo(
        total_bytes=memory.total,
        available_bytes=memory.available,
        used_bytes=memory.used,
        percent_used=memory.percent,
    )


def collect_disks() -> list[DiskInfo]:
    """Collect accessible logical disk partitions."""
    result: list[DiskInfo] = []
    seen: set[str] = set()

    for partition in psutil.disk_partitions(all=False):
        if partition.mountpoint in seen:
            continue
        seen.add(partition.mountpoint)

        try:
            usage = psutil.disk_usage(partition.mountpoint)
        except (PermissionError, OSError):
            continue

        result.append(
            DiskInfo(
                device=partition.device,
                mountpoint=partition.mountpoint,
                filesystem=partition.fstype or "Unknown",
                total_bytes=usage.total,
                used_bytes=usage.used,
                free_bytes=usage.free,
                percent_used=usage.percent,
            )
        )

    return result


def collect_network() -> list[NetworkInfo]:
    """Collect network interface addresses."""
    result: list[NetworkInfo] = []
    addresses = psutil.net_if_addrs()

    for interface, entries in sorted(addresses.items()):
        ip_addresses: list[str] = []
        mac_addresses: list[str] = []

        for entry in entries:
            if entry.family in (socket.AF_INET, socket.AF_INET6):
                ip_addresses.append(entry.address)
            elif getattr(entry.family, "name", "") in {"AF_LINK", "AF_PACKET"}:
                mac_addresses.append(entry.address)

        result.append(
            NetworkInfo(
                interface=interface,
                addresses=ip_addresses,
                mac_addresses=mac_addresses,
            )
        )

    return result


def collect_inventory() -> Inventory:
    """Collect a complete read-only system inventory."""
    windows_hardware: dict[str, list[dict[str, Any]]] | None = None
    windows_hardware_error: str | None = None

    if platform.system() == "Windows":
        try:
            windows_hardware = collect_windows_hardware()
        except RuntimeError as exc:
            windows_hardware_error = str(exc)

    return Inventory(
        collected_at=datetime.now(UTC).isoformat(),
        system=collect_system_info(),
        cpu=collect_cpu_info(),
        memory=collect_memory_info(),
        disks=collect_disks(),
        network=collect_network(),
        windows_hardware=windows_hardware,
        windows_hardware_error=windows_hardware_error,
    )