from pathlib import Path

from analyzer.adapters.fastapi import FastApiRouteScanner
from analyzer.adapters.report import MarkdownReportFormatter, TableReportFormatter
from analyzer.ports import ReportFormatter, RouteScanner


def create_route_scanner(backend: str, source_root: Path) -> RouteScanner:
    if backend == "fastapi":
        return FastApiRouteScanner(source_root)
    raise ValueError(f"Unsupported backend: {backend}")


def create_report_formatter(name: str) -> ReportFormatter:
    if name == "table":
        return TableReportFormatter()
    if name == "markdown":
        return MarkdownReportFormatter()
    raise ValueError(f"Unsupported formatter: {name}")
