"""Inventory report generation."""
import json
from pathlib import Path

from techinspect.models import Inventory


def save_json_report(inventory: Inventory, destination: Path) -> Path:
    """Save inventory as UTF-8 JSON."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(inventory.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return destination


def format_summary(inventory: Inventory) -> str:
    """Create a human-readable inventory summary."""
    lines = [
        "TECHINSPECT - SYSTEM INVENTORY",
        "=" * 40,
        f"Host: {inventory.system.hostname}",
        f"OS: {inventory.system.operating_system} {inventory.system.architecture}",
        f"OS version: {inventory.system.os_version}",
        f"Processor: {inventory.system.processor}",
        f"CPU cores: {inventory.cpu.physical_cores} physical / "
        f"{inventory.cpu.logical_cores} logical",
        f"RAM: {inventory.memory.total_bytes / (1024 ** 3):.2f} GB "
        f"({inventory.memory.percent_used:.1f}% used)",
        f"Disk partitions: {len(inventory.disks)}",
        f"Network interfaces: {len(inventory.network)}",
        f"Collected: {inventory.collected_at}",
        "",
        "DISKS",
    ]

    for disk in inventory.disks:
        total_gb = disk.total_bytes / (1024 ** 3)
        lines.append(
            f"{disk.device} [{disk.mountpoint}] - "
            f"{total_gb:.2f} GB, {disk.percent_used:.1f}% used"
        )

    lines.extend(["", "NETWORK INTERFACES"])
    for interface in inventory.network:
        addresses = ", ".join(interface.addresses) or "No IP address"
        lines.append(f"{interface.interface}: {addresses}")

    if inventory.windows_hardware is not None:
        hardware = inventory.windows_hardware
        lines.extend(["", "WINDOWS HARDWARE"])
        for section, label in (
            ("baseboard", "Motherboards"),
            ("bios", "BIOS/UEFI"),
            ("physical_disks", "Physical disks"),
            ("memory_modules", "Memory modules"),
            ("usb_devices", "USB devices"),
        ):
            lines.append(f"{label}: {len(hardware.get(section, []))}")

    if inventory.windows_hardware_error:
        lines.extend(["", "Windows hardware collection warning:",
                      inventory.windows_hardware_error])

    return "\n".join(lines)