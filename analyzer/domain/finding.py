from dataclasses import dataclass

from analyzer.domain.endpoint import Endpoint
from analyzer.domain.severity import Severity


@dataclass(frozen=True)
class Finding:
    check: str
    severity: Severity
    endpoint: Endpoint
    message: str
