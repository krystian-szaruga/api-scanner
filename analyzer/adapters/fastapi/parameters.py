import re
from dataclasses import dataclass

from tree_sitter import Node

from analyzer.adapters.source.tree import node_text
from analyzer.domain import Parameter, ParameterLocation


def parse_parameters(
    parameters_node: Node,
    source: bytes,
    route_path: str,
) -> list[Parameter]:
    path_names = set(re.findall(r"{\s*([^}:]+)", route_path))
    parameters: list[Parameter] = []
    for child in parameters_node.named_children:
        parameter = _parse_parameter(child, source, path_names)
        if parameter is not None:
            parameters.append(parameter)
    return parameters


def _parse_parameter(
    child: Node,
    source: bytes,
    path_names: set[str],
) -> Parameter | None:
    if child.type in SKIPPED_PARAMETER_TYPES:
        return None
    parts = _parameter_parts(child)
    if parts.name is None:
        return None
    name = node_text(parts.name, source)
    if name in SKIPPED_PARAMETER_NAMES:
        return None
    type_text = _optional_text(parts.type, source)
    default_text = _optional_text(parts.default, source)
    if _is_skipped(type_text, default_text):
        return None
    location = _location(type_text, default_text, name, path_names)
    resolved = _required_and_default(default_text)
    required = resolved.required
    default = resolved.default
    if location is ParameterLocation.PATH:
        required = True
        default = None
    return Parameter(
        name=name,
        location=location,
        type=type_text,
        required=required,
        default=default,
    )


def _optional_text(node: Node | None, source: bytes) -> str | None:
    return node_text(node, source) if node is not None else None


def _is_skipped(type_text: str | None, default_text: str | None) -> bool:
    if default_text is not None and "Depends(" in default_text:
        return True
    if type_text is not None and "Depends(" in type_text:
        return True
    return type_text in SKIPPED_PARAMETER_TYPES_TEXT


def _location(
    type_text: str | None,
    default_text: str | None,
    name: str,
    path_names: set[str],
) -> ParameterLocation:
    location = _location_from_text(f"{type_text or ''} {default_text or ''}")
    if location is not None:
        return location
    if name in path_names:
        return ParameterLocation.PATH
    return ParameterLocation.QUERY


def _parameter_parts(node: Node) -> ParameterParts:
    if node.type == "identifier":
        return ParameterParts(name=node, type=None, default=None)
    value = node.child_by_field_name("value")
    name = node.child_by_field_name("name")
    type_node = node.child_by_field_name("type")
    if name is None and node.named_children:
        name = node.named_children[0]
    if type_node is None:
        type_node = _fallback_type(node, value)
    return ParameterParts(name=name, type=type_node, default=value)


def _fallback_type(node: Node, value: Node | None) -> Node | None:
    for child in node.named_children[1:]:
        if child is not value:
            return child
    return None


def _location_from_text(text: str) -> ParameterLocation | None:
    for name, location in LOCATION_MARKERS:
        if re.search(rf"\b{name}\s*\(", text):
            return location
    return None


def _required_and_default(default_text: str | None) -> RequiredDefault:
    if default_text is None:
        return RequiredDefault(required=True, default=None)
    text = default_text.strip()
    if re.match(r"^(Query|Path|Body|Header|Cookie)\(", text):
        return _factory_default(text)
    if text == "...":
        return RequiredDefault(required=True, default=None)
    if text == "None":
        return RequiredDefault(required=False, default=None)
    return RequiredDefault(required=False, default=text)


def _factory_default(text: str) -> RequiredDefault:
    inner = text[text.find("(") + 1:]
    if inner.lstrip().startswith("...") or "default=..." in text.replace(" ", ""):
        return RequiredDefault(required=True, default=None)
    return RequiredDefault(required=False, default=text)


@dataclass(frozen=True)
class ParameterParts:
    name: Node | None
    type: Node | None
    default: Node | None


@dataclass(frozen=True)
class RequiredDefault:
    required: bool
    default: str | None


SKIPPED_PARAMETER_NAMES = {"self", "cls", "request", "response", "background_tasks"}
SKIPPED_PARAMETER_TYPES = {
    "list_splat_pattern",
    "dictionary_splat_pattern",
    "positional_separator",
    "keyword_separator",
}
SKIPPED_PARAMETER_TYPES_TEXT = {"Request", "Response", "BackgroundTasks"}
LOCATION_MARKERS = (
    ("Path", ParameterLocation.PATH),
    ("Body", ParameterLocation.BODY),
    ("Header", ParameterLocation.HEADER),
    ("Cookie", ParameterLocation.COOKIE),
    ("Query", ParameterLocation.QUERY),
)
