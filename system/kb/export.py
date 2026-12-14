"""Export the knowledge base to other tools: Protégé (OWL), SWI-Prolog and Neo4j (Cypher).

    python -m kb.export        writes the files into exports/

The Prolog and Cypher files are generated from the same data. They are provided so the
knowledge can be opened in those tools; the evaluation in this project runs on the Python
engines (rules, ontology, graph), not on SWI-Prolog or Neo4j.
"""
from __future__ import annotations

from pathlib import Path

from .model import KnowledgeBase
from . import ontology

PROLOG_RULES = """
animal(X) :- carnivore(X).
animal(X) :- herbivore(X).
eaten(X) :- eats(_, X).
eatsIndirectly(X, Y) :- eats(X, Y).
eatsIndirectly(X, Z) :- eats(X, Y), eatsIndirectly(Y, Z).
competes(X, Y) :- eats(X, Z), eats(Y, Z), X \\== Y.
otherPredator(H, P) :- eats(P, H), eats(Q, H), P \\== Q.
reachesPlant(X) :- eatsIndirectly(X, P), producer(P).
apex(X) :- carnivore(X), \\+ eaten(X).
uncontrolled(H) :- herbivore(H), \\+ eaten(H).
soleControl(P, H) :- herbivore(H), eats(P, H), \\+ otherPredator(H, P).
cutOff(X) :- animal(X), \\+ reachesPlant(X).
exposed(P) :- uncontrolled(H), eats(H, P), producer(P).
violation(carnivore_eats_only_animals, X, Y) :- carnivore(X), eats(X, Y), producer(Y).
violation(herbivore_eats_only_plants, X, Y) :- herbivore(X), eats(X, Y), animal(Y).
violation(producer_eats_nothing, X, Y) :- producer(X), eats(X, Y).

% Try:  ?- apex(X).   ?- eatsIndirectly(wolf, Z).   ?- soleControl(P, H).
%       Remove the wolf: retractall(eats(wolf, _)), retract(carnivore(wolf)), then ?- exposed(P).
"""

CYPHER_QUERIES = """
// Species with a single predator
MATCH (p:Species)-[:EATS]->(h:Species {diet:'herbivore'})
WHERE NOT EXISTS { MATCH (q:Species)-[:EATS]->(h) WHERE q <> p }
RETURN p.name AS predator, h.name AS herbivore;

// What the wolf depends on
MATCH (:Species {name:'wolf'})-[:EATS*]->(x:Species {diet:'producer'})
RETURN DISTINCT x.name;

// Plants exposed if the wolf disappears
MATCH (h:Species {diet:'herbivore'})
WHERE NOT EXISTS { MATCH (q:Species)-[:EATS]->(h) WHERE q.name <> 'wolf' }
MATCH (h)-[:EATS]->(p:Species {diet:'producer'})
RETURN DISTINCT p.name;
"""


def to_prolog(kb: KnowledgeBase) -> str:
    lines = ["% Generated from data/species.csv and data/eats.csv", ":- discontiguous eats/2.", ""]
    for kind in ("carnivore", "herbivore", "producer"):
        lines += ["%s(%s)." % (kind, n) for n in kb.names(kind)]
    lines += ["lives_in(%s, %s)." % (s.name, s.habitat) for s in kb.species.values() if s.habitat]
    lines += ["eats(%s, %s)." % p for p in kb.pairs()]
    return "\n".join(lines) + "\n" + PROLOG_RULES


def to_cypher(kb: KnowledgeBase) -> str:
    lines = ["// Generated from data/species.csv and data/eats.csv", "MATCH (n) DETACH DELETE n;"]
    for s in kb.species.values():
        lines.append("CREATE (:Species {name:'%s', diet:'%s', habitat:'%s', scientific:'%s'});"
                     % (s.name, s.kind, s.habitat, s.scientific))
    for a, b in kb.pairs():
        lines.append("MATCH (a:Species {name:'%s'}), (b:Species {name:'%s'}) CREATE (a)-[:EATS]->(b);" % (a, b))
    return "\n".join(lines) + "\n" + CYPHER_QUERIES


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "exports"
    out.mkdir(exist_ok=True)
    kb = KnowledgeBase.load()
    ontology.serialize(kb, out / "yellowstone.ttl", "turtle")
    ontology.serialize(kb, out / "yellowstone.owl", "xml")
    (out / "yellowstone.pl").write_text(to_prolog(kb), encoding="utf-8")
    (out / "yellowstone.cypher").write_text(to_cypher(kb), encoding="utf-8")
    print("wrote", ", ".join(sorted(p.name for p in out.iterdir())))


if __name__ == "__main__":
    main()
