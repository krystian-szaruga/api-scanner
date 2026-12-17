from collections.abc import Hashable, Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar

from analyzer.adapters.source.paths import join_paths

K = TypeVar("K", bound=Hashable)
E = TypeVar("E")


@dataclass(frozen=True)
class RouterSpec(Generic[E]):
    prefix: str
    extras: tuple[E, ...] = ()


@dataclass(frozen=True)
class IncludeEdge(Generic[K, E]):
    parent: K
    prefix: str
    extras: tuple[E, ...] = ()
    hidden: bool = False


@dataclass(frozen=True)
class ResolvedChain(Generic[E]):
    prefix: str
    extras: tuple[E, ...] = ()
    hidden: bool = False


def resolve_chains(
    key: K,
    routers: Mapping[K, RouterSpec[E]],
    incoming: Mapping[K, list[IncludeEdge[K, E]]],
    visited: frozenset[K] = frozenset(),
) -> list[ResolvedChain[E]]:
    if key in visited:
        return []
    router = routers.get(key) or RouterSpec(prefix="", extras=())
    edges = incoming.get(key)
    if not edges:
        return [ResolvedChain(prefix=router.prefix, extras=router.extras)]
    results: list[ResolvedChain[E]] = []
    for edge in edges:
        for parent in resolve_chains(
            edge.parent,
            routers,
            incoming,
            visited | {key},
        ):
            results.append(
                ResolvedChain(
                    prefix=join_paths(parent.prefix, edge.prefix, router.prefix),
                    extras=(*parent.extras, *edge.extras, *router.extras),
                    hidden=parent.hidden or edge.hidden,
                )
            )
    return results
