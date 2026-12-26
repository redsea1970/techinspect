"""Tests for Windows hardware inventory."""
import json
import shutil
import subprocess

import pytest

from techinspect.windows_inventory import collect_windows_hardware


def mock_powershell(
    monkeypatch: pytest.MonkeyPatch,
    stdout: str = "{}",
    stderr: str = "",
    returncode: int = 0,
) -> None:
    completed = subprocess.CompletedProcess(
        args=["powershell.exe"],
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )
    monkeypatch.setattr(shutil, "which", lambda _: "powershell.exe")
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: completed)


def test_powershell_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shutil, "which", lambda _: None)
    assert collect_windows_hardware() is None


def test_collects_hardware_json(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "baseboard": [{"Manufacturer": "Example"}],
        "bios": [{"SMBIOSBIOSVersion": "1.0"}],
        "physical_disks": [],
        "memory_modules": [],
        "usb_devices": [],
    }
    mock_powershell(monkeypatch, json.dumps(payload))

    result = collect_windows_hardware()

    assert result is not None
    assert result["baseboard"][0]["Manufacturer"] == "Example"
    assert result["bios"][0]["SMBIOSBIOSVersion"] == "1.0"
    assert result["usb_devices"] == []
    assert result["physical_disks"] == []


def test_single_object_is_normalized_to_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, json.dumps({"baseboard": {"Product": "Board"}}))

    result = collect_windows_hardware()

    assert result is not None
    assert result["baseboard"] == [{"Product": "Board"}]


def test_invalid_json_raises_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, "not-json")

    with pytest.raises(RuntimeError, match="invalid JSON"):
        collect_windows_hardware()


def test_non_dict_json_raises_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, json.dumps(["unexpected"]))

    with pytest.raises(RuntimeError, match="Unexpected"):
        collect_windows_hardware()


def test_invalid_section_type_raises_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, json.dumps({"bios": "invalid"}))

    with pytest.raises(RuntimeError, match="Invalid hardware inventory section"):
        collect_windows_hardware()


def test_non_dict_entries_are_filtered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, json.dumps({"usb_devices": [{"Name": "USB"}, "invalid"]}))

    result = collect_windows_hardware()

    assert result is not None
    assert result["usb_devices"] == [{"Name": "USB"}]


def test_powershell_error_uses_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, stderr="CIM access denied", returncode=1)

    with pytest.raises(RuntimeError, match="CIM access denied"):
        collect_windows_hardware()


def test_powershell_error_without_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_powershell(monkeypatch, returncode=1)

    with pytest.raises(RuntimeError, match="Unknown PowerShell"):
        collect_windows_hardware()


def test_timeout_raises_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(shutil, "which", lambda _: "powershell.exe")

    def raise_timeout(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired("powershell.exe", 45)

    monkeypatch.setattr(subprocess, "run", raise_timeout)

    with pytest.raises(RuntimeError, match="timed out"):
        collect_windows_hardware()