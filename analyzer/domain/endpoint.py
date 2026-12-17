from dataclasses import dataclass

from analyzer.domain.parameter import Parameter
from analyzer.domain.source_ref import SourceRef


@dataclass(frozen=True)
class Endpoint:
    method: str
    path: str
    handler: str
    parameters: list[Parameter]
    auth: bool
    roles: list[str]
    hidden: bool
    source: SourceRef
