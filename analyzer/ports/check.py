from typing import Protocol

from analyzer.domain import Endpoint, Finding


class Check(Protocol):
    @property
    def name(self) -> str: ...

    def run(self, endpoints: list[Endpoint]) -> list[Finding]: ...
