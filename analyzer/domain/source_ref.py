from dataclasses import dataclass


@dataclass(frozen=True)
class SourceRef:
    file: str
    line: int
