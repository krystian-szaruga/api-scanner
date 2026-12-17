from collections.abc import Iterator

from tree_sitter import Language, Node, Parser


def build_parser(language: object) -> Parser:
    return Parser(Language(language))


def node_text(node: Node, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode()


def walk(node: Node) -> Iterator[Node]:
    stack = [node]
    while stack:
        current = stack.pop()
        yield current
        stack.extend(reversed(current.named_children))
