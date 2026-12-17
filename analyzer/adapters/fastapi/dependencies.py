from tree_sitter import Node

from analyzer.adapters.fastapi.ast_utils import (
    callable_name,
    split_arguments,
    string_value,
)
from analyzer.adapters.fastapi.models import AuthInfo, DependencyInfo
from analyzer.adapters.source.tree import node_text, walk


def keyword_dependencies(
    keywords: dict[str, Node],
    source: bytes,
) -> tuple[DependencyInfo, ...]:
    node = keywords.get("dependencies")
    if node is None:
        return ()
    return tuple(dependencies_from_node(node, source))


def parameter_dependencies(
    parameters_node: Node | None,
    source: bytes,
) -> tuple[DependencyInfo, ...]:
    if parameters_node is None:
        return ()
    return tuple(dependencies_from_node(parameters_node, source))


def dependencies_from_node(
    node: Node,
    source: bytes,
) -> list[DependencyInfo]:
    result: list[DependencyInfo] = []
    for child in walk(node):
        dependency = _parse_depends_call(child, source)
        if dependency is not None:
            result.append(dependency)
    return result


def auth_from_dependencies(
    dependencies: tuple[DependencyInfo, ...],
) -> AuthInfo:
    auth = False
    roles: list[str] = []
    for dependency in dependencies:
        if dependency.name in AUTH_DEPENDENCIES:
            auth = True
        if dependency.roles:
            auth = True
            roles.extend(dependency.roles)
    return AuthInfo(auth=auth, roles=tuple(roles))


def _parse_depends_call(node: Node, source: bytes) -> DependencyInfo | None:
    if node.type != "call":
        return None
    function = node.child_by_field_name("function")
    if function is None:
        return None
    if node_text(function, source).split(".")[-1] != "Depends":
        return None
    positional = split_arguments(node, source).positional
    if not positional:
        return None
    target = positional[0]
    name = callable_name(target, source)
    if not name:
        return None
    return DependencyInfo(name=name, roles=_roles_from_target(target, source))


def _roles_from_target(target: Node, source: bytes) -> tuple[str, ...]:
    if target.type != "call":
        return ()
    if callable_name(target, source) != "RolesBasedAuthChecker":
        return ()
    arguments = target.child_by_field_name("arguments")
    if arguments is None:
        return ()
    roles: list[str] = []
    for inner in walk(arguments):
        role = _role_from_node(inner, source)
        if role is not None:
            roles.append(role)
    return tuple(roles)


def _role_from_node(node: Node, source: bytes) -> str | None:
    if node.type == "string":
        return string_value(node, source) or None
    if node.type == "attribute":
        return node_text(node, source).split(".")[-1]
    return None


AUTH_DEPENDENCIES = {"get_current_user", "get_current_active_user"}
