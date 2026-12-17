from dataclasses import dataclass
from pathlib import Path

from tree_sitter import Node

from analyzer.adapters.fastapi.ast_utils import (
    CallArguments,
    keyword_is_false,
    split_arguments,
    string_value,
)
from analyzer.adapters.fastapi.dependencies import (
    keyword_dependencies,
    parameter_dependencies,
)
from analyzer.adapters.fastapi.models import RouteDef
from analyzer.adapters.fastapi.parameters import parse_parameters
from analyzer.adapters.source.tree import node_text, walk
from analyzer.domain import Parameter, SourceRef


def parse_decorated(
    module: str,
    path: Path,
    source: bytes,
    node: Node,
) -> list[RouteDef]:
    function = _function_info(node, source)
    if function is None:
        return []
    routes: list[RouteDef] = []
    for expression in _decorator_expressions(node):
        routes.extend(
            _routes_from_decorator(module, path, source, expression, function)
        )
    return routes


def _function_info(node: Node, source: bytes) -> FunctionInfo | None:
    definition = node.child_by_field_name("definition")
    if definition is None and node.named_children:
        definition = node.named_children[-1]
    if definition is None or definition.type not in FUNCTION_TYPES:
        return None
    name_node = definition.child_by_field_name("name")
    if name_node is None:
        return None
    return FunctionInfo(
        handler=node_text(name_node, source),
        line=definition.start_point[0] + 1,
        parameters_node=definition.child_by_field_name("parameters"),
    )


def _decorator_expressions(node: Node) -> list[Node]:
    expressions: list[Node] = []
    for child in node.named_children:
        if child.type != "decorator" or not child.named_children:
            continue
        expressions.append(child.named_children[0])
    return expressions


def _routes_from_decorator(
    module: str,
    path: Path,
    source: bytes,
    expression: Node,
    function: FunctionInfo,
) -> list[RouteDef]:
    target = _route_target(expression, source)
    if target is None:
        return []
    arguments = split_arguments(expression, source)
    route_path = _route_path(arguments, source)
    if route_path is None:
        return []
    parameters = _parameters(function.parameters_node, source, route_path)
    dependencies = (
        *keyword_dependencies(arguments.keywords, source),
        *parameter_dependencies(function.parameters_node, source),
    )
    source_ref = SourceRef(file=str(path), line=function.line)
    return [
        RouteDef(
            module=module,
            router_var=target.router_var,
            method=method,
            path=route_path,
            handler=function.handler,
            parameters=tuple(parameters),
            hidden=keyword_is_false(
                arguments.keywords,
                source,
                "include_in_schema",
            ),
            source=source_ref,
            dependencies=dependencies,
        )
        for method in _methods(target.decorator, arguments, source)
    ]


def _route_target(expression: Node, source: bytes) -> RouteTarget | None:
    if expression.type != "call":
        return None
    function = expression.child_by_field_name("function")
    if function is None or function.type != "attribute":
        return None
    target = function.child_by_field_name("object")
    attribute = function.child_by_field_name("attribute")
    if target is None or attribute is None or target.type != "identifier":
        return None
    decorator = node_text(attribute, source)
    if decorator not in ROUTE_DECORATORS:
        return None
    return RouteTarget(router_var=node_text(target, source), decorator=decorator)


def _route_path(arguments: CallArguments, source: bytes) -> str | None:
    if not arguments.positional:
        return None
    return string_value(arguments.positional[0], source)


def _parameters(
    parameters_node: Node | None,
    source: bytes,
    route_path: str,
) -> list[Parameter]:
    if parameters_node is None:
        return []
    return parse_parameters(parameters_node, source, route_path)


def _methods(
    decorator: str,
    arguments: CallArguments,
    source: bytes,
) -> list[str]:
    if decorator != "api_route":
        return [decorator.upper()]
    node = arguments.keywords.get("methods")
    if node is None:
        return ["GET"]
    methods = _string_values(node, source)
    return methods or ["GET"]


def _string_values(node: Node, source: bytes) -> list[str]:
    values: list[str] = []
    for child in walk(node):
        if child.type != "string":
            continue
        value = string_value(child, source)
        if value:
            values.append(value.upper())
    return values


@dataclass(frozen=True)
class FunctionInfo:
    handler: str
    line: int
    parameters_node: Node | None


@dataclass(frozen=True)
class RouteTarget:
    router_var: str
    decorator: str


FUNCTION_TYPES = {"function_definition", "async_function_definition"}
ROUTE_DECORATORS = {
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "options",
    "head",
    "trace",
    "api_route",
}
