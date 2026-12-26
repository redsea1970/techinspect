"""Command-line interface."""
import argparse
from pathlib import Path

from techinspect.collector import collect_inventory
from techinspect.reporter import format_summary, save_json_report


def main() -> None:
    """Run the TechInspect inventory command."""
    parser = argparse.ArgumentParser(
        prog="techinspect",
        description="Read-only technical inventory of this computer.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/inventory.json"),
        help="JSON report destination (default: reports/inventory.json)",
    )
    args = parser.parse_args()

    inventory = collect_inventory()
    report_path = save_json_report(inventory, args.output)

    print(format_summary(inventory))
    print(f"\nJSON report saved: {report_path.resolve()}")


if __name__ == "__main__":
    main()