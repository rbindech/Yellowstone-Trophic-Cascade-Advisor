"""Three interchangeable engines with the same interface, used for cross-validation.

Every method takes a knowledge base and returns plain Python sets, normalised so that the
results of the three engines can be compared with ==.
    apex, uncontrolled, exposed, cut_off  -> set of names
    indirect(kb, name)                    -> set of names
    competes                              -> set of (a, b) with a < b
    sole_control                          -> set of (predator, herbivore)
    violations                            -> set of (law, eater, eaten)
"""
from __future__ import annotations

from typing import Set, Tuple

from . import graph as G
from . import ontology as O
from .rules import derive


def _sorted_pairs(pairs) -> Set[Tuple[str, str]]:
    return {tuple(sorted(p)) for p in pairs}


class _OneEntryCache:
    """Remember the last structure built for a knowledge base (the same kb object is queried many times)."""

    def __init__(self, build):
        self._build, self._last = build, None

    def __call__(self, kb):
        if self._last is None or self._last[0] is not kb:
            self._last = (kb, self._build(kb))
        return self._last[1]


class RulesEngine:
    name = "rules"

    def __init__(self):
        self._d = _OneEntryCache(derive)

    def apex(self, kb): return self._d(kb).names("apex")
    def uncontrolled(self, kb): return self._d(kb).names("uncontrolled")
    def exposed(self, kb): return self._d(kb).names("exposed")
    def cut_off(self, kb): return self._d(kb).names("cutOff")
    def indirect(self, kb, name): return {b for a, b in self._d(kb).get("eatsIndirectly") if a == name}
    def competes(self, kb): return _sorted_pairs(self._d(kb).get("competes"))
    def sole_control(self, kb): return set(self._d(kb).get("soleControl"))
    def violations(self, kb): return {tuple(t) for t in self._d(kb).get("violation")}


class OntologyEngine:
    name = "ontology"

    def __init__(self):
        self._g = _OneEntryCache(O.reason)

    def _q(self, kb, key, *fmt):
        query = O.SPARQL[key] % fmt if fmt else O.SPARQL[key]
        return O.select(self._g(kb), query)

    def apex(self, kb): return {r[0] for r in self._q(kb, "apex")}
    def uncontrolled(self, kb): return {r[0] for r in self._q(kb, "uncontrolled")}
    def exposed(self, kb): return {r[0] for r in self._q(kb, "exposed")}
    def cut_off(self, kb): return {r[0] for r in self._q(kb, "cut_off")}
    def indirect(self, kb, name): return {r[0] for r in self._q(kb, "indirect", name)}
    def competes(self, kb): return _sorted_pairs(self._q(kb, "competes"))
    def sole_control(self, kb): return set(self._q(kb, "sole_control"))

    def violations(self, kb):
        """Law violations as (law, eater, eaten): the ontology reports the clashing individuals."""
        found = O.violations(self._g(kb))
        names = {x for x, _, _ in found}
        return {("ontology-clash", x, "") for x in names}


class GraphEngine:
    name = "graph"

    def apex(self, kb): return G.apex(kb)
    def uncontrolled(self, kb): return G.uncontrolled(kb)
    def exposed(self, kb): return G.exposed(kb)
    def cut_off(self, kb): return G.cut_off(kb)
    def indirect(self, kb, name): return G.eats_indirectly(kb, name)
    def competes(self, kb): return G.competes(kb)
    def sole_control(self, kb): return G.sole_control(kb)
    def violations(self, kb): return G.violations(kb)


ENGINES = [RulesEngine(), OntologyEngine(), GraphEngine()]
