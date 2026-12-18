from analyzer.domain import Endpoint, Finding, Parameter
from analyzer.ports import ReportFormatter


class TableReportFormatter(ReportFormatter):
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
        widths = [
            max(len(row[column]) for row in rows)
            for column in range(len(headers))
        ]
        lines = [
            "  ".join(
                cell.ljust(widths[column])
                for column, cell in enumerate(row)
            )
            for row in rows
        ]
        lines.insert(1, "  ".join("-" * width for width in widths))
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
