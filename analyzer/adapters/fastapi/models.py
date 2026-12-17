from dataclasses import dataclass, field
from pathlib import Path

from analyzer.adapters.source.router_graph import RouterSpec
from analyzer.domain import Parameter, SourceRef


@dataclass(frozen=True)
class DependencyInfo:
    name: str
    roles: tuple[str, ...]


@dataclass(frozen=True)
class AuthInfo:
    auth: bool
    roles: tuple[str, ...]


@dataclass(frozen=True)
class ImportBinding:
    module: str
    attribute: str | None


@dataclass(frozen=True)
class RouterKey:
    module: str
    name: str


@dataclass(frozen=True)
class RouterAssignment:
    name: str
    spec: RouterSpec[DependencyInfo]


@dataclass(frozen=True)
class RouteDef:
    module: str
    router_var: str
    method: str
    path: str
    handler: str
    parameters: tuple[Parameter, ...]
    hidden: bool
    source: SourceRef
    dependencies: tuple[DependencyInfo, ...]


@dataclass(frozen=True)
class RawInclude:
    parent_var: str
    target_text: str
    prefix: str
    dependencies: tuple[DependencyInfo, ...]
    hidden: bool = False


@dataclass
class FileInfo:
    module: str
    path: Path
    imports: dict[str, ImportBinding] = field(default_factory=dict)
    routers: dict[str, RouterSpec[DependencyInfo]] = field(default_factory=dict)
    routes: list[RouteDef] = field(default_factory=list)
    includes: list[RawInclude] = field(default_factory=list)
