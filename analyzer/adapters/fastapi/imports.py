import re
from pathlib import Path

from tree_sitter import Node

from analyzer.adapters.fastapi.models import FileInfo, ImportBinding, RouterKey
from analyzer.adapters.source.tree import node_text


def parse_from_import(node: Node, source: bytes, info: FileInfo) -> None:
    text = node_text(node, source).replace("\\\n", " ")
    match = re.match(r"from\s+([\w\.]+)\s+import\s+(.+)", text, re.S)
    if not match:
        return
    for entry in _entries(match.group(2)):
        _add_from_import(info, match.group(1), entry)


def parse_import(node: Node, source: bytes, info: FileInfo) -> None:
    text = node_text(node, source).replace("\\\n", " ")
    match = re.match(r"import\s+(.+)", text, re.S)
    if not match:
        return
    for entry in _entries(match.group(1)):
        _add_import(info, entry)


def resolve_target(
    info: FileInfo,
    target_text: str,
    modules: dict[str, Path],
) -> RouterKey | None:
    if "." in target_text:
        return _resolve_dotted_target(info, target_text, modules)
    return _resolve_local_target(info, target_text, modules)


def _resolve_local_target(
    info: FileInfo,
    target_text: str,
    modules: dict[str, Path],
) -> RouterKey | None:
    if target_text in info.routers:
        return RouterKey(module=info.module, name=target_text)
    binding = info.imports.get(target_text)
    if binding is None or binding.attribute is None:
        return None
    module = _match_module(binding.module, modules)
    if module is None:
        return None
    return RouterKey(module=module, name=binding.attribute)


def _resolve_dotted_target(
    info: FileInfo,
    target_text: str,
    modules: dict[str, Path],
) -> RouterKey | None:
    parts = target_text.split(".")
    binding = info.imports.get(parts[0])
    if binding is None or binding.attribute is not None:
        return None
    module_name = ".".join([binding.module, *parts[1:-1]])
    module = _match_module(module_name, modules)
    if module is None:
        return None
    return RouterKey(module=module, name=parts[-1])


def _entries(raw: str) -> list[str]:
    names = raw.strip().strip("()").replace("\n", " ")
    entries = []
    for entry in names.split(","):
        cleaned = entry.strip()
        if cleaned and cleaned != "*":
            entries.append(cleaned)
    return entries


def _add_from_import(info: FileInfo, module_name: str, entry: str) -> None:
    parts = re.split(r"\s+as\s+", entry)
    original = parts[0].strip().split(".")[-1]
    alias = parts[1].strip() if len(parts) > 1 else original
    info.imports[alias] = ImportBinding(module=module_name, attribute=original)


def _add_import(info: FileInfo, entry: str) -> None:
    parts = re.split(r"\s+as\s+", entry)
    if len(parts) < 2:
        return
    info.imports[parts[1].strip()] = ImportBinding(
        module=parts[0].strip(),
        attribute=None,
    )


def _match_module(name: str, modules: dict[str, Path]) -> str | None:
    if name in modules:
        return name
    candidates = [
        module
        for module in modules
        if module.endswith(f".{name}") or name.endswith(f".{module}")
    ]
    return candidates[0] if len(candidates) == 1 else None
