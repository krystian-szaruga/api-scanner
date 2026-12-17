from dataclasses import dataclass
from enum import StrEnum


class ParameterLocation(StrEnum):
    QUERY = "query"
    PATH = "path"
    BODY = "body"
    HEADER = "header"
    COOKIE = "cookie"


@dataclass(frozen=True)
class Parameter:
    name: str
    location: ParameterLocation
    type: str
    required: bool = True
    default: str | None = None
