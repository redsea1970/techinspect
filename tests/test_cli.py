"""Tests for the command-line interface."""
import json
import runpy
from pathlib import Path

from pytest import CaptureFixture, MonkeyPatch

from techinspect.cli import main


def test_cli_creates_report(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
    capsys: CaptureFixture[str],
) -> None:
    destination = tmp_path / "inventory.json"
    monkeypatch.setattr(
        "sys.argv",
        ["techinspect", "--output", str(destination)],
    )

    main()

    assert destination.exists()
    data = json.loads(destination.read_text(encoding="utf-8"))
    assert data["system"]["hostname"]
    assert "TECHINSPECT" in capsys.readouterr().out


def test_cli_uses_default_report_path(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["techinspect"])

    main()

    assert (tmp_path / "reports" / "inventory.json").exists()



def test_cli_module_entrypoint(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["techinspect"])
    script = Path(__file__).parents[1] / "src" / "techinspect" / "cli.py"

    runpy.run_path(str(script), run_name="__main__")

    assert (tmp_path / "reports" / "inventory.json").exists()
