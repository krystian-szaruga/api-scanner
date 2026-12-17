from typing import Protocol

from analyzer.domain import Endpoint, Finding


class ReportFormatter(Protocol):
    def format(
        self,
        endpoints: list[Endpoint],
        findings: list[Finding],
    ) -> str: ...
