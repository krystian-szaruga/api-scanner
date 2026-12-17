from pathlib import Path

import tree_sitter_python
from tree_sitter import Parser

from analyzer.adapters.fastapi.dependencies import auth_from_dependencies
from analyzer.adapters.fastapi.imports import resolve_target
from analyzer.adapters.fastapi.models import DependencyInfo, FileInfo, RawInclude, RouteDef, RouterKey
from analyzer.adapters.fastapi.module_parser import module_name, parse_module
from analyzer.adapters.source import (
    IncludeEdge,
    ResolvedChain,
    RouterSpec,
    build_parser,
    join_paths,
    resolve_chains,
)
from analyzer.domain import Endpoint
from analyzer.ports import RouteScanner


class FastApiRouteScanner(RouteScanner):
    def __init__(self, source_root: Path) -> None:
        self._source_root = source_root

    def scan(self) -> list[Endpoint]:
        files = sorted(self._source_root.rglob("*.py"))
        modules = _modules(self._source_root, files)
        file_infos = _parse_files(self._source_root, files)
        routers = _collect_routers(file_infos)
        routes = _collect_routes(file_infos)
        incoming = _build_incoming(file_infos, modules)
        return _build_endpoints(routes, routers, incoming)


def _modules(root: Path, files: list[Path]) -> dict[str, Path]:
    return {module_name(root, path): path for path in files}


def _parse_files(root: Path, files: list[Path]) -> dict[str, FileInfo]:
    parser = build_parser(tree_sitter_python.language())
    file_infos: dict[str, FileInfo] = {}
    for path in files:
        module = module_name(root, path)
        file_infos[module] = _parse_file(module, path, parser)
    return file_infos


def _parse_file(module: str, path: Path, parser: Parser) -> FileInfo:
    source = path.read_bytes()
    tree = parser.parse(source)
    return parse_module(module, path, source, tree.root_node)


def _collect_routers(
    file_infos: dict[str, FileInfo],
) -> dict[RouterKey, RouterSpec[DependencyInfo]]:
    routers: dict[RouterKey, RouterSpec[DependencyInfo]] = {}
    for module, info in file_infos.items():
        for name, router in info.routers.items():
            routers[RouterKey(module=module, name=name)] = router
    return routers


def _collect_routes(file_infos: dict[str, FileInfo]) -> list[RouteDef]:
    routes: list[RouteDef] = []
    for info in file_infos.values():
        routes.extend(info.routes)
    return routes


def _build_incoming(
    file_infos: dict[str, FileInfo],
    modules: dict[str, Path],
) -> dict[RouterKey, list[IncludeEdge[RouterKey, DependencyInfo]]]:
    incoming: dict[RouterKey, list[IncludeEdge[RouterKey, DependencyInfo]]] = {}
    for info in file_infos.values():
        for raw in info.includes:
            _add_include(incoming, info, raw, modules)
    return incoming


def _add_include(
    incoming: dict[RouterKey, list[IncludeEdge[RouterKey, DependencyInfo]]],
    info: FileInfo,
    raw: RawInclude,
    modules: dict[str, Path],
) -> None:
    child = resolve_target(info, raw.target_text, modules)
    if child is None:
        return
    parent = RouterKey(module=info.module, name=raw.parent_var)
    edge = IncludeEdge(
        parent=parent,
        prefix=raw.prefix,
        extras=raw.dependencies,
        hidden=raw.hidden,
    )
    incoming.setdefault(child, []).append(edge)


def _build_endpoints(
    routes: list[RouteDef],
    routers: dict[RouterKey, RouterSpec[DependencyInfo]],
    incoming: dict[RouterKey, list[IncludeEdge[RouterKey, DependencyInfo]]],
) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    for route in routes:
        endpoints.extend(_endpoints_for_route(route, routers, incoming))
    return endpoints


def _endpoints_for_route(
    route: RouteDef,
    routers: dict[RouterKey, RouterSpec[DependencyInfo]],
    incoming: dict[RouterKey, list[IncludeEdge[RouterKey, DependencyInfo]]],
) -> list[Endpoint]:
    key = RouterKey(module=route.module, name=route.router_var)
    chains = resolve_chains(key, routers, incoming)
    return [_endpoint_for_chain(route, chain) for chain in chains]


def _endpoint_for_chain(
    route: RouteDef,
    chain: ResolvedChain[DependencyInfo],
) -> Endpoint:
    dependencies = (*chain.extras, *route.dependencies)
    auth = auth_from_dependencies(dependencies)
    return Endpoint(
        method=route.method,
        path=join_paths(chain.prefix, route.path),
        handler=route.handler,
        parameters=list(route.parameters),
        auth=auth.auth,
        roles=list(auth.roles),
        hidden=route.hidden or chain.hidden,
        source=route.source,
    )
