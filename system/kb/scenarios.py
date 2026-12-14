"""User-level scenarios built on the rule engine, with the ontology as a second opinion.

    remove_species  what happens when one or more species disappear
    assert_link     is a new feeding link compatible with the natural laws
    ask             direct questions about the knowledge base
    ranking         impact of removing each species
    predict_return  structural effect of a predator returning (used for validation)
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .model import KnowledgeBase, UnknownSpeciesError
from .rules import derive
from . import ontology as O


@dataclass
class RemovalResult:
    removed: List[str]
    released: List[str]          # herbivores that lose their last predator
    exposed: List[str]           # plants now eaten by an uncontrolled herbivore
    cut_off: List[str]           # animals that can no longer reach any plant
    impact: int = 0
    mechanism: str = "none"      # predator lost | food lost | both | none
    explanation: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class AssertResult:
    eater: str
    eaten: str
    accepted: bool
    already_known: bool
    rule_violations: List[str]
    ontology_clashes: List[str]
    engines_agree: bool
    new_indirect: List[Tuple[str, str]] = field(default_factory=list)
    new_competes: List[Tuple[str, str]] = field(default_factory=list)
    message: str = ""

    def to_dict(self) -> Dict:
        return asdict(self)


def remove_species(kb: KnowledgeBase, names: Sequence[str]) -> RemovalResult:
    names = list(dict.fromkeys(names))
    for n in names:
        kb.require(n)
    before, after_kb = derive(kb), kb.without(names)
    after = derive(after_kb)
    released = sorted(after.names("uncontrolled") - before.names("uncontrolled"))
    exposed = sorted(after.names("exposed") - before.names("exposed"))
    cut = sorted(after.names("cutOff") - before.names("cutOff"))
    lines: List[str] = []
    for h in released:
        lines += ["%s is released from predation:" % h] + after.explain("uncontrolled", h, depth=1)
    for p in exposed:
        lines += ["%s is exposed to grazing:" % p] + after.explain("exposed", p, depth=1)
    for x in cut:
        lines += ["%s loses all food sources:" % x] + after.explain("cutOff", x, depth=1)
    pred_lost, food_lost = bool(released or exposed), bool(cut)
    mechanism = "both" if pred_lost and food_lost else "predator lost" if pred_lost else "food lost" if food_lost else "none"
    return RemovalResult(names, released, exposed, cut, len(released) + len(exposed) + len(cut), mechanism, lines)


def assert_link(kb: KnowledgeBase, eater: str, eaten: str) -> AssertResult:
    kb.require(eater), kb.require(eaten)
    if kb.has_link(eater, eaten):
        return AssertResult(eater, eaten, True, True, [], [], True, message="Link already in the knowledge base.")
    new_kb = kb.with_link(eater, eaten)
    base, mod = derive(kb), derive(new_kb)
    rule_viol = sorted(mod.explain("violation", *v, depth=0)[0].split(" [")[0]
                       for v in mod.get("violation") - base.get("violation"))
    onto = O.violations(O.reason(new_kb))
    clashes = ["%s is both %s and %s" % t for t in onto]
    accepted = not rule_viol
    agree = accepted == (not clashes)
    if accepted:
        new_ind = sorted(mod.get("eatsIndirectly") - base.get("eatsIndirectly"))
        new_comp = sorted({tuple(sorted(p)) for p in mod.get("competes")} - {tuple(sorted(p)) for p in base.get("competes")})
        msg = "Accepted: the link respects every natural law."
    else:
        new_ind, new_comp, msg = [], [], "Rejected: the link breaks a natural law."
    return AssertResult(eater, eaten, accepted, False, rule_viol, clashes, agree, new_ind, new_comp, msg)


def ask(kb: KnowledgeBase, what: str, arg: Optional[str] = None) -> Dict:
    r = derive(kb)
    if what == "apex":
        return {"what": what, "result": sorted(r.names("apex"))}
    if what == "indirect":
        kb.require(arg)
        return {"what": what, "arg": arg, "result": sorted(b for a, b in r.get("eatsIndirectly") if a == arg)}
    if what == "competes":
        return {"what": what, "result": sorted("%s / %s" % p for p in {tuple(sorted(p)) for p in r.get("competes")})}
    if what == "sole_control":
        return {"what": what, "result": sorted("%s -> %s" % p for p in r.get("soleControl"))}
    if what == "why":
        raise ValueError("use remove_species for explanations")
    raise ValueError("unknown question %r" % what)


def ranking(kb: KnowledgeBase) -> List[Dict]:
    rows = []
    for n in kb.names():
        res = remove_species(kb, [n])
        rows.append({"species": n, "kind": kb.species[n].kind, "impact": res.impact, "mechanism": res.mechanism})
    return sorted(rows, key=lambda r: (-r["impact"], r["species"]))


def predict_return(kb: KnowledgeBase, predator: str) -> Dict[str, str]:
    """Structural prediction of what happens to each species when `predator` returns.

    decrease  the species is eaten by the predator
    increase  the species is a plant that is exposed while the predator is absent
    none      the model has no mechanism that links the species to the predator
    """
    absent = remove_species(kb, [predator])
    eaten = {b for a, b in kb.pairs() if a == predator}
    out = {}
    for n in kb.names():
        if n == predator:
            continue
        out[n] = "decrease" if n in eaten else "increase" if n in absent.exposed else "none"
    return out
