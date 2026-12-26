"""Read-only Windows hardware inventory through CIM."""
import json
import shutil
import subprocess
from typing import Any

POWERSHELL_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$usb = @(
    Get-CimInstance Win32_PnPEntity -Filter "PNPClass = 'USB'" |
    ForEach-Object {
        $id = [string]$_.PNPDeviceID
        $vid = if ($id -match 'VID_([0-9A-Fa-f]{4})') { $Matches[1] } else { $null }
        $productCode = if ($id -match 'PID_([0-9A-Fa-f]{4})') { $Matches[1] } else { $null }
        [PSCustomObject]@{
            Name = $_.Name
            Manufacturer = $_.Manufacturer
            Status = $_.Status
            VendorId = $vid
            ProductId = $productCode
        }
    }
)

$result = @{
    baseboard = @(
        Get-CimInstance Win32_BaseBoard |
        Select-Object Manufacturer, Product, Version
    )
    bios = @(
        Get-CimInstance Win32_BIOS |
        Select-Object Manufacturer, SMBIOSBIOSVersion, ReleaseDate
    )
    physical_disks = @(
        Get-CimInstance Win32_DiskDrive |
        Select-Object Model, Manufacturer, InterfaceType, MediaType, Size, Status
    )
    memory_modules = @(
        Get-CimInstance Win32_PhysicalMemory |
        Select-Object Manufacturer, PartNumber, Capacity, Speed, ConfiguredClockSpeed
    )
    usb_devices = $usb
}

ConvertTo-Json -InputObject $result -Depth 5 -Compress
"""


def collect_windows_hardware() -> dict[str, list[dict[str, Any]]] | None:
    """Collect hardware details on Windows; return None if PowerShell is absent."""
    if shutil.which("powershell.exe") is None:
        return None

    command = [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        POWERSHELL_SCRIPT,
    ]

    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Windows hardware inventory timed out after 45 seconds.") from exc

    if process.returncode != 0:
        message = process.stderr.strip() or "Unknown PowerShell/CIM error."
        raise RuntimeError(f"Windows hardware inventory failed: {message}")

    try:
        data: Any = json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("PowerShell returned invalid JSON for hardware inventory.") from exc

    if not isinstance(data, dict):
        raise RuntimeError("Unexpected hardware inventory response.")

    expected_keys = {
        "baseboard",
        "bios",
        "physical_disks",
        "memory_modules",
        "usb_devices",
    }
    result: dict[str, list[dict[str, Any]]] = {}

    for key in expected_keys:
        entries = data.get(key, [])
        if isinstance(entries, dict):
            entries = [entries]
        if not isinstance(entries, list):
            raise RuntimeError(f"Invalid hardware inventory section: {key}")
        result[key] = [entry for entry in entries if isinstance(entry, dict)]

    return result