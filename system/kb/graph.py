"""Graph engine: the same questions answered with NetworkX graph algorithms.

This module deliberately does not use the rule engine or the ontology. It is the third,
independent implementation used to cross-check the other two (see evaluation/).
"""
from __future__ import annotations

from typing import Dict, List, Set, Tuple

import networkx as nx


def digraph(kb) -> nx.DiGraph:
    g = nx.DiGraph()
    for s in kb.species.values():
        g.add_node(s.name, kind=s.kind)
    g.add_edges_from(kb.pairs())
    return g


def eats_indirectly(kb, name: str) -> Set[str]:
    return set(nx.descendants(digraph(kb), name))


def apex(kb) -> Set[str]:
    g = digraph(kb)
    return {n for n, d in g.nodes(data=True) if d["kind"] == "carnivore" and g.in_degree(n) == 0}


def competes(kb) -> Set[Tuple[str, str]]:
    g = digraph(kb)
    out = set()
    for a in g:
        for b in g:
            if a < b and set(g.successors(a)) & set(g.successors(b)):
                out.add((a, b))
    return out


def uncontrolled(kb) -> Set[str]:
    g = digraph(kb)
    return {n for n, d in g.nodes(data=True) if d["kind"] == "herbivore" and g.in_degree(n) == 0}


def exposed(kb) -> Set[str]:
    g = digraph(kb)
    free = uncontrolled(kb)
    return {p for h in free for p in g.successors(h) if g.nodes[p]["kind"] == "producer"}


def cut_off(kb) -> Set[str]:
    g = digraph(kb)
    plants = {n for n, d in g.nodes(data=True) if d["kind"] == "producer"}
    return {n for n, d in g.nodes(data=True)
            if d["kind"] != "producer" and not any(nx.has_path(g, n, p) for p in plants)}


def sole_control(kb) -> Set[Tuple[str, str]]:
    g = digraph(kb)
    out = set()
    for h, d in g.nodes(data=True):
        if d["kind"] == "herbivore" and g.in_degree(h) == 1:
            out.add((next(iter(g.predecessors(h))), h))
    return out


def violations(kb) -> Set[Tuple[str, str, str]]:
    g = digraph(kb)
    out = set()
    for a, b in g.edges:
        ka, kb_ = g.nodes[a]["kind"], g.nodes[b]["kind"]
        if ka == "carnivore" and kb_ == "producer":
            out.add(("carnivore-eats-only-animals", a, b))
        if ka == "herbivore" and kb_ in ("carnivore", "herbivore"):
            out.add(("herbivore-eats-only-plants", a, b))
        if ka == "producer":
            out.add(("producer-eats-nothing", a, b))
    return out


# ---- analytics that only a graph engine offers ---------------------------------
def betweenness(kb) -> Dict[str, float]:
    return nx.betweenness_centrality(digraph(kb), normalized=False)


def jaccard(kb) -> Dict[Tuple[str, str], float]:
    g = digraph(kb)
    animals = sorted(n for n, d in g.nodes(data=True) if d["kind"] != "producer")
    out = {}
    for i, a in enumerate(animals):
        for b in animals[i + 1:]:
            A, B = set(g.successors(a)), set(g.successors(b))
            if A | B:
                out[(a, b)] = len(A & B) / len(A | B)
    return out
