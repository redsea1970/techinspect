"""Data models for hardware inventory."""
from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class SystemInfo:
    hostname: str
    operating_system: str
    os_version: str
    architecture: str
    processor: str
    python_version: str


@dataclass
class CpuInfo:
    physical_cores: int | None
    logical_cores: int
    current_frequency_mhz: float | None


@dataclass
class MemoryInfo:
    total_bytes: int
    available_bytes: int
    used_bytes: int
    percent_used: float


@dataclass
class DiskInfo:
    device: str
    mountpoint: str
    filesystem: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    percent_used: float


@dataclass
class NetworkInfo:
    interface: str
    addresses: list[str]
    mac_addresses: list[str]


@dataclass
class Inventory:
    collected_at: str
    system: SystemInfo
    cpu: CpuInfo
    memory: MemoryInfo
    disks: list[DiskInfo]
    network: list[NetworkInfo]
    windows_hardware: dict[str, list[dict[str, Any]]] | None = None
    windows_hardware_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert inventory to a JSON-compatible dictionary."""
        return asdict(self)