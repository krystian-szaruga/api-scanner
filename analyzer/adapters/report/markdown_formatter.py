from analyzer.domain import Endpoint, Finding, Parameter
from analyzer.ports import ReportFormatter


class MarkdownReportFormatter(ReportFormatter):
    def format(
        self,
        endpoints: list[Endpoint],
        findings: list[Finding],
    ) -> str:
        headers = (
            "METHOD",
            "PATH",
            "HANDLER",
            "AUTH",
            "ROLES",
            "HIDDEN",
            "PARAMETERS (name:location:type:required)",
            "SOURCE",
        )
        rows = [headers, *(_row(endpoint) for endpoint in endpoints)]
        widths = _widths(rows, len(headers))
        lines = [_row_line(headers, widths), _separator_line(widths)]
        lines.extend(_row_line(row, widths) for row in rows[1:])
        return "\n".join(lines)


def _row(endpoint: Endpoint) -> tuple[str, ...]:
    return (
        endpoint.method,
        endpoint.path,
        endpoint.handler,
        str(endpoint.auth),
        ",".join(endpoint.roles) or "-",
        str(endpoint.hidden),
        ",".join(_parameter(parameter) for parameter in endpoint.parameters) or "-",
        f"{endpoint.source.file}:{endpoint.source.line}",
    )


def _parameter(parameter: Parameter) -> str:
    return f"{parameter.name}:{parameter.location}:{parameter.type}:{parameter.required}"


def _widths(rows: list[tuple[str, ...]], count: int) -> list[int]:
    return [max(len(row[column]) for row in rows) for column in range(count)]


def _row_line(row: tuple[str, ...], widths: list[int]) -> str:
    cells = [cell.ljust(widths[column]) for column, cell in enumerate(row)]
    return "| " + " | ".join(cells) + " |"


def _separator_line(widths: list[int]) -> str:
    return "| " + " | ".join("-" * width for width in widths) + " |"
