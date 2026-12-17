from tree_sitter import Node

from analyzer.adapters.fastapi.ast_utils import (
    keyword_is_false,
    split_arguments,
    string_value,
)
from analyzer.adapters.fastapi.dependencies import keyword_dependencies
from analyzer.adapters.fastapi.models import RawInclude, RouterAssignment
from analyzer.adapters.source.router_graph import RouterSpec
from analyzer.adapters.source.tree import node_text


def parse_router_assignment(source: bytes, node: Node) -> RouterAssignment | None:
    left = node.child_by_field_name("left")
    right = node.child_by_field_name("right")
    if left is None or right is None or left.type != "identifier":
        return None
    if not _is_router_factory(right, source):
        return None
    arguments = split_arguments(right, source)
    spec = RouterSpec(
        prefix=_prefix(arguments.keywords, source),
        extras=keyword_dependencies(arguments.keywords, source),
    )
    return RouterAssignment(name=node_text(left, source), spec=spec)


def parse_include(source: bytes, call: Node) -> RawInclude | None:
    parent = _include_owner(call, source)
    if parent is None:
        return None
    arguments = split_arguments(call, source)
    if not arguments.positional:
        return None
    return RawInclude(
        parent_var=parent,
        target_text=node_text(arguments.positional[0], source).strip(),
        prefix=_prefix(arguments.keywords, source),
        dependencies=keyword_dependencies(arguments.keywords, source),
        hidden=keyword_is_false(arguments.keywords, source, "include_in_schema"),
    )


def _is_router_factory(node: Node, source: bytes) -> bool:
    if node.type != "call":
        return False
    function = node.child_by_field_name("function")
    if function is None:
        return False
    return node_text(function, source).split(".")[-1] in ROUTER_FACTORIES


def _prefix(keywords: dict[str, Node], source: bytes) -> str:
    node = keywords.get("prefix")
    if node is None:
        return ""
    return string_value(node, source) or ""


def _include_owner(call: Node, source: bytes) -> str | None:
    function = call.child_by_field_name("function")
    if function is None or function.type != "attribute":
        return None
    attribute = function.child_by_field_name("attribute")
    parent = function.child_by_field_name("object")
    if attribute is None or parent is None or parent.type != "identifier":
        return None
    if node_text(attribute, source) != "include_router":
        return None
    return node_text(parent, source)


ROUTER_FACTORIES = {"FastAPI", "APIRouter"}
