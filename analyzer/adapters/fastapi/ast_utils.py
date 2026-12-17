import ast
from dataclasses import dataclass

from tree_sitter import Node

from analyzer.adapters.source.tree import node_text


@dataclass
class CallArguments:
    positional: list[Node]
    keywords: dict[str, Node]


def split_arguments(call: Node, source: bytes) -> CallArguments:
    arguments = call.child_by_field_name("arguments")
    if arguments is None:
        return CallArguments(positional=[], keywords={})
    positional: list[Node] = []
    keywords: dict[str, Node] = {}
    for child in arguments.named_children:
        if child.type == "keyword_argument":
            _add_keyword(child, source, keywords)
        else:
            positional.append(child)
    return CallArguments(positional=positional, keywords=keywords)


def string_value(node: Node, source: bytes) -> str | None:
    try:
        value = ast.literal_eval(node_text(node, source))
    except (SyntaxError, ValueError):
        return None
    return value if isinstance(value, str) else None


def callable_name(node: Node, source: bytes) -> str:
    if node.type == "call":
        function = node.child_by_field_name("function")
        if function is None:
            return ""
        node = function
    if node.type in {"identifier", "attribute"}:
        return node_text(node, source).split(".")[-1]
    return ""


def keyword_is_false(
    keywords: dict[str, Node],
    source: bytes,
    name: str,
) -> bool:
    node = keywords.get(name)
    if node is None:
        return False
    return node_text(node, source).strip() == "False"


def _add_keyword(child: Node, source: bytes, keywords: dict[str, Node]) -> None:
    key = child.child_by_field_name("name")
    value = child.child_by_field_name("value")
    if key is not None and value is not None:
        keywords[node_text(key, source)] = value
