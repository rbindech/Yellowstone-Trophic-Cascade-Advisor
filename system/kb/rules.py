"""A small stratified Datalog engine and the rule base of the system.

Rules are data (Rule objects), not code, so the rule base can be read, tested and exported
(see kb/export.py). The engine supports positive atoms, negation as failure (not) and
inequality (neq). Negation is only allowed on predicates defined in earlier strata.
Every derived fact keeps the rule and the facts that produced it, which gives explanations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence, Set, Tuple

Fact = Tuple  # (predicate, arg1, arg2, ...)


def is_var(term) -> bool:
    return isinstance(term, str) and term.startswith("?")


@dataclass(frozen=True)
class Rule:
    name: str
    head: tuple
    body: tuple
    doc: str = ""  # explanation template, variables written {x}, {h}...

    def validate(self) -> None:
        bound = set()
        for atom in self.body:
            if atom[0] not in ("not", "neq"):
                bound |= {t for t in atom[1:] if is_var(t)}
        for atom in self.body:
            if atom[0] == "not":
                need = {t for t in atom[1][1:] if is_var(t)}
            elif atom[0] == "neq":
                need = {t for t in atom[1:] if is_var(t)}
            else:
                continue
            if not need <= bound:
                raise ValueError("rule %s: unsafe variable in %r" % (self.name, atom))
        if not {t for t in self.head[1:] if is_var(t)} <= bound:
            raise ValueError("rule %s: unsafe head" % self.name)


def R(name, head, *body, doc=""):
    return Rule(name, head, tuple(body), doc)


# --------------------------------------------------------------------------
# Rule base. Stratum 0 only uses positive recursion; stratum 1 negates stratum 0.
# --------------------------------------------------------------------------
STRATUM_0 = [
    R("animal-c", ("animal", "?x"), ("carnivore", "?x"), doc="{x} is a carnivore, so an animal"),
    R("animal-h", ("animal", "?x"), ("herbivore", "?x"), doc="{x} is a herbivore, so an animal"),
    R("eaten", ("eaten", "?x"), ("eats", "?y", "?x"), doc="{y} eats {x}"),
    R("indirect-1", ("eatsIndirectly", "?x", "?y"), ("eats", "?x", "?y"), doc="{x} eats {y}"),
    R("indirect-n", ("eatsIndirectly", "?x", "?z"), ("eats", "?x", "?y"), ("eatsIndirectly", "?y", "?z"),
      doc="{x} eats {y}, which leads to {z}"),
    R("competes", ("competes", "?x", "?y"), ("eats", "?x", "?z"), ("eats", "?y", "?z"), ("neq", "?x", "?y"),
      doc="{x} and {y} both eat {z}"),
    R("other-predator", ("otherPredator", "?h", "?p"), ("eats", "?p", "?h"), ("eats", "?q", "?h"), ("neq", "?p", "?q"),
      doc="{h} is also eaten by {q}"),
    R("reaches-plant", ("reachesPlant", "?x"), ("eatsIndirectly", "?x", "?p"), ("producer", "?p"),
      doc="{x} can reach the plant {p}"),
    # Natural laws used as integrity constraints
    R("law-carnivore", ("violation", "carnivore-eats-only-animals", "?x", "?y"),
      ("carnivore", "?x"), ("eats", "?x", "?y"), ("producer", "?y"),
      doc="{x} is a carnivore but eats the plant {y}"),
    R("law-herbivore", ("violation", "herbivore-eats-only-plants", "?x", "?y"),
      ("herbivore", "?x"), ("eats", "?x", "?y"), ("animal", "?y"),
      doc="{x} is a herbivore but eats the animal {y}"),
    R("law-producer", ("violation", "producer-eats-nothing", "?x", "?y"),
      ("producer", "?x"), ("eats", "?x", "?y"),
      doc="{x} is a producer but eats {y}"),
]

STRATUM_1 = [
    R("apex", ("apex", "?x"), ("carnivore", "?x"), ("not", ("eaten", "?x")),
      doc="{x} is a carnivore and nothing eats it"),
    R("uncontrolled", ("uncontrolled", "?h"), ("herbivore", "?h"), ("not", ("eaten", "?h")),
      doc="{h} is a herbivore and no species eats it"),
    R("sole-control", ("soleControl", "?p", "?h"), ("herbivore", "?h"), ("eats", "?p", "?h"),
      ("not", ("otherPredator", "?h", "?p")),
      doc="{p} is the only predator of {h}"),
    R("cut-off", ("cutOff", "?x"), ("animal", "?x"), ("not", ("reachesPlant", "?x")),
      doc="{x} is an animal that cannot reach any plant"),
    R("exposed", ("exposed", "?p"), ("uncontrolled", "?h"), ("eats", "?h", "?p"), ("producer", "?p"),
      doc="{h} has no predator and eats the plant {p}"),
]

STRATA = [STRATUM_0, STRATUM_1]


class Result:
    """Derived facts and their justifications."""

    def __init__(self, facts, why, rules):
        self.facts: Dict[str, Set[tuple]] = facts
        self._why = why
        self._rules = rules

    def get(self, pred: str) -> Set[tuple]:
        return set(self.facts.get(pred, ()))

    def names(self, pred: str) -> Set[str]:
        """Unary predicate as a set of names."""
        return {a[0] for a in self.facts.get(pred, ())}

    def holds(self, pred: str, *args) -> bool:
        return tuple(args) in self.facts.get(pred, ())

    def explain(self, pred: str, *args, depth: int = 3, _level: int = 0) -> List[str]:
        """Human-readable justification of a derived fact (one line per step)."""
        fact = (pred,) + tuple(args)
        if fact not in self._why:
            return ["  " * _level + "%s%s is a given fact" % (pred, tuple(args) if args else "")]
        rule_name, support, binding = self._why[fact]
        rule = self._rules[rule_name]
        text = rule.doc.format(**{k.lstrip("?"): v for k, v in binding.items()}) if rule.doc else rule_name
        lines = ["  " * _level + "%s [%s]" % (text, rule_name)]
        if _level < depth:
            for s in support:
                if s in self._why:
                    lines += self.explain(s[0], *s[1:], depth=depth, _level=_level + 1)
        return lines


class Engine:
    def __init__(self, strata: Sequence[Sequence[Rule]]):
        self.strata = [list(s) for s in strata]
        self.rules = {r.name: r for s in self.strata for r in s}
        for r in self.rules.values():
            r.validate()
        for k, stratum in enumerate(self.strata):
            same_or_later = {r.head[0] for s in self.strata[k:] for r in s}
            for r in stratum:
                for atom in r.body:
                    if atom[0] == "not" and atom[1][0] in same_or_later:
                        raise ValueError("rule %s negates %s which is not in an earlier stratum" % (r.name, atom[1][0]))

    def run(self, base: Dict[str, Set[tuple]]) -> Result:
        facts: Dict[str, Set[tuple]] = {p: set(v) for p, v in base.items()}
        why: Dict[Fact, tuple] = {}
        for stratum in self.strata:
            changed = True
            while changed:
                changed = False
                for rule in stratum:
                    for binding, support in _solve(rule.body, 0, {}, facts, ()):
                        args = tuple(binding[t] if is_var(t) else t for t in rule.head[1:])
                        pred = rule.head[0]
                        if args not in facts.setdefault(pred, set()):
                            facts[pred].add(args)
                            why[(pred,) + args] = (rule.name, support, binding)
                            changed = True
        return Result(facts, why, self.rules)


def _resolve(term, binding):
    return binding[term] if is_var(term) else term


def _solve(body, i, binding, facts, support):
    if i == len(body):
        yield binding, support
        return
    atom = body[i]
    if atom[0] == "not":
        inner = atom[1]
        ground = tuple(_resolve(t, binding) for t in inner[1:])
        if ground not in facts.get(inner[0], ()):
            yield from _solve(body, i + 1, binding, facts, support)
        return
    if atom[0] == "neq":
        if _resolve(atom[1], binding) != _resolve(atom[2], binding):
            yield from _solve(body, i + 1, binding, facts, support)
        return
    for args in list(facts.get(atom[0], ())):
        if len(args) != len(atom) - 1:
            continue
        nb = dict(binding)
        ok = True
        for term, value in zip(atom[1:], args):
            if is_var(term):
                if term in nb and nb[term] != value:
                    ok = False
                    break
                nb[term] = value
            elif term != value:
                ok = False
                break
        if ok:
            yield from _solve(body, i + 1, nb, facts, support + ((atom[0],) + args,))


ENGINE = Engine(STRATA)


def derive(kb) -> Result:
    """Run the rule base on a knowledge base."""
    return ENGINE.run(kb.facts())
