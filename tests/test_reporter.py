"""Tests for report generation."""
import json
from dataclasses import replace
from pathlib import Path

from techinspect.collector import collect_inventory
from techinspect.reporter import format_summary, save_json_report


def test_json_report_is_created(tmp_path: Path) -> None:
    inventory = collect_inventory()
    destination = tmp_path / "nested" / "inventory.json"

    result = save_json_report(inventory, destination)

    assert result.exists()
    data = json.loads(result.read_text(encoding="utf-8"))
    assert data["system"]["hostname"]


def test_summary_contains_main_sections() -> None:
    summary = format_summary(collect_inventory())

    assert "TECHINSPECT" in summary
    assert "DISKS" in summary
    assert "NETWORK INTERFACES" in summary



def test_summary_includes_windows_hardware_warning() -> None:
    inventory = replace(
        collect_inventory(),
        windows_hardware_error="CIM access denied",
    )

    summary = format_summary(inventory)

    assert "Windows hardware collection warning:" in summary
    assert "CIM access denied" in summary
