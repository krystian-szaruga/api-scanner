from pathlib import Path

from tree_sitter import Node

from analyzer.adapters.fastapi.imports import parse_from_import, parse_import
from analyzer.adapters.fastapi.models import FileInfo
from analyzer.adapters.fastapi.routers import parse_include, parse_router_assignment
from analyzer.adapters.fastapi.routes import parse_decorated


def module_name(root: Path, path: Path) -> str:
    relative = path.relative_to(root)
    parts = list(relative.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def parse_module(
    module: str,
    path: Path,
    source: bytes,
    root: Node,
) -> FileInfo:
    info = FileInfo(module=module, path=path)
    for child in root.named_children:
        _parse_top_level(module, path, source, child, info)
    return info


def _parse_top_level(
    module: str,
    path: Path,
    source: bytes,
    node: Node,
    info: FileInfo,
) -> None:
    if node.type == "import_from_statement":
        parse_from_import(node, source, info)
    elif node.type == "import_statement":
        parse_import(node, source, info)
    elif node.type == "expression_statement":
        _parse_expression(source, node, info)
    elif node.type == "decorated_definition":
        info.routes.extend(parse_decorated(module, path, source, node))


def _parse_expression(source: bytes, node: Node, info: FileInfo) -> None:
    if not node.named_children:
        return
    expression = node.named_children[0]
    if expression.type == "assignment":
        _parse_assignment(source, expression, info)
    elif expression.type == "call":
        _parse_include(source, expression, info)


def _parse_assignment(source: bytes, node: Node, info: FileInfo) -> None:
    assignment = parse_router_assignment(source, node)
    if assignment is not None:
        info.routers[assignment.name] = assignment.spec


def _parse_include(source: bytes, node: Node, info: FileInfo) -> None:
    include = parse_include(source, node)
    if include is not None:
        info.includes.append(include)
