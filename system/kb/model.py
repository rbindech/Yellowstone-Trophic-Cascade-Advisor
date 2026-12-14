"""Knowledge base model: species, feeding links, loading and validation.

The knowledge base is plain data (two CSV files) so it can be edited without touching code.
Every feeding link records its evidence level and its source id (see data/sources.csv).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
KINDS = ("carnivore", "herbivore", "producer")


class UnknownSpeciesError(KeyError):
    """Raised when a scenario names a species that is not in the knowledge base."""


@dataclass(frozen=True)
class Species:
    name: str
    kind: str
    habitat: str
    scientific: str


@dataclass(frozen=True)
class Link:
    eater: str
    eaten: str
    evidence: str = "user"
    source: str = "user"


class KnowledgeBase:
    """Immutable-style container: every modifying method returns a new knowledge base."""

    def __init__(self, species: Iterable[Species], links: Iterable[Link]):
        self.species: Dict[str, Species] = {s.name: s for s in species}
        self.links: List[Link] = list(links)
        self._validate()

    # ---- construction -------------------------------------------------
    @classmethod
    def load(cls, data_dir: Path = DATA_DIR) -> "KnowledgeBase":
        with open(Path(data_dir) / "species.csv", newline="", encoding="utf-8") as f:
            species = [Species(r["name"], r["kind"], r["habitat"], r["scientific"]) for r in csv.DictReader(f)]
        with open(Path(data_dir) / "eats.csv", newline="", encoding="utf-8") as f:
            links = [Link(r["eater"], r["eaten"], r["evidence"], r["source"]) for r in csv.DictReader(f)]
        return cls(species, links)

    def _validate(self) -> None:
        for s in self.species.values():
            if s.kind not in KINDS:
                raise ValueError("unknown kind %r for %s" % (s.kind, s.name))
        for l in self.links:
            for n in (l.eater, l.eaten):
                if n not in self.species:
                    raise UnknownSpeciesError(n)

    # ---- access ---------------------------------------------------------
    def require(self, name: str) -> Species:
        if name not in self.species:
            raise UnknownSpeciesError(name)
        return self.species[name]

    def names(self, kind: str = None) -> List[str]:
        return sorted(n for n, s in self.species.items() if kind is None or s.kind == kind)

    def pairs(self) -> List[Tuple[str, str]]:
        return [(l.eater, l.eaten) for l in self.links]

    def has_link(self, eater: str, eaten: str) -> bool:
        return (eater, eaten) in set(self.pairs())

    # ---- derived knowledge bases ------------------------------------
    def without(self, names: Iterable[str]) -> "KnowledgeBase":
        gone = set(names)
        for n in gone:
            self.require(n)
        return KnowledgeBase(
            [s for s in self.species.values() if s.name not in gone],
            [l for l in self.links if l.eater not in gone and l.eaten not in gone],
        )

    def with_link(self, eater: str, eaten: str, evidence: str = "user", source: str = "user") -> "KnowledgeBase":
        self.require(eater)
        self.require(eaten)
        if self.has_link(eater, eaten):
            return self
        return KnowledgeBase(self.species.values(), self.links + [Link(eater, eaten, evidence, source)])

    # ---- facts for the rules engine ----------------------------------
    def facts(self) -> Dict[str, Set[tuple]]:
        f: Dict[str, Set[tuple]] = {"carnivore": set(), "herbivore": set(), "producer": set(), "eats": set(), "livesIn": set()}
        for s in self.species.values():
            f[s.kind].add((s.name,))
            if s.habitat:
                f["livesIn"].add((s.name, s.habitat))
        for l in self.links:
            f["eats"].add((l.eater, l.eaten))
        return f
