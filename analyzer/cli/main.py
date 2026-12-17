import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from analyzer.adapters import create_report_formatter, create_route_scanner
from analyzer.ports import ReportFormatter, RouteScanner

load_dotenv()

DEFAULT_BACKEND = os.getenv("API_ANALYZER_BACKEND", "fastapi")
DEFAULT_PATH = Path(os.getenv("API_ANALYZER_PATH", "."))
DEFAULT_FORMAT = os.getenv("API_ANALYZER_FORMAT", "markdown")
DEFAULT_OUTPUT = Path(os.getenv("API_ANALYZER_OUTPUT", "report.md"))


def main() -> None:
    parser = argparse.ArgumentParser(prog="api-analyzer")
    parser.add_argument("--backend", choices=["fastapi"], default=DEFAULT_BACKEND)
    parser.add_argument("--path", default=DEFAULT_PATH)
    parser.add_argument("--format", choices=["table", "markdown"], default=DEFAULT_FORMAT)
    parser.add_argument("--output", default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    source_root = Path(args.path)
    if not source_root.is_dir():
        raise SystemExit(f"Not a directory: {source_root}")
    scanner: RouteScanner = create_route_scanner(args.backend, source_root)
    endpoints = scanner.scan()
    formatter: ReportFormatter = create_report_formatter(args.format)
    report = formatter.format(endpoints, [])
    print(report)
    output_path = Path(args.output)
    output_path.write_text(f"{report}\n", encoding="utf-8")


if __name__ == "__main__":
    main()