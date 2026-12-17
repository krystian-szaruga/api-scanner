from typing import Protocol

from analyzer.domain import Endpoint


class RouteScanner(Protocol):
    def scan(self) -> list[Endpoint]: ...
