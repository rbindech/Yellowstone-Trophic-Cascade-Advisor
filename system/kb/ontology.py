"""Ontology engine: OWL axioms + OWL 2 RL reasoning + SPARQL (rdflib and owlrl).

The terminology (TBox) states the natural laws as axioms. The knowledge base becomes the
assertions (ABox). The reasoner completes the graph; SPARQL then asks questions, with
FILTER NOT EXISTS giving the closed-world step that OWL alone does not provide.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Set, Tuple

import owlrl
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF

NS = "http://example.org/yellowstone#"
E = Namespace(NS)

TBOX = """
@prefix : <%s> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<http://example.org/yellowstone> a owl:Ontology ;
    rdfs:label "Yellowstone trophic cascade ontology" .

:Organism a owl:Class .
:Animal rdfs:subClassOf :Organism .
:Plant rdfs:subClassOf :Organism .
:Carnivore rdfs:subClassOf :Animal .
:Herbivore rdfs:subClassOf :Animal .
:Producer rdfs:subClassOf :Plant .
:Habitat a owl:Class .

# Natural laws as axioms
:Animal owl:disjointWith :Plant .
:Carnivore owl:disjointWith :Herbivore .
:Carnivore rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :eats ; owl:allValuesFrom :Animal ] .
:Herbivore rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :eats ; owl:allValuesFrom :Plant ] .

:eats a owl:ObjectProperty ; rdfs:domain :Animal ; rdfs:range :Organism ;
    rdfs:subPropertyOf :eatsIndirectly ; owl:inverseOf :eatenBy .
:eatsIndirectly a owl:ObjectProperty, owl:TransitiveProperty .
:livesIn a owl:ObjectProperty ; rdfs:domain :Animal ; rdfs:range :Habitat .
:scientificName a owl:DatatypeProperty ; rdfs:range xsd:string .
""" % NS

KIND_CLASS = {"carnivore": "Carnivore", "herbivore": "Herbivore", "producer": "Producer"}
DISJOINT = [("Animal", "Plant"), ("Carnivore", "Herbivore")]

SPARQL = {
    "apex": "SELECT ?x WHERE { ?x a :Carnivore . FILTER NOT EXISTS { ?y :eats ?x } }",
    "indirect": "SELECT ?x WHERE { :%s :eatsIndirectly ?x }",
    "competes": "SELECT DISTINCT ?a ?b WHERE { ?a :eats ?z . ?b :eats ?z . FILTER(STR(?a) < STR(?b)) }",
    "sole_control": ("SELECT DISTINCT ?p ?h WHERE { ?h a :Herbivore . ?p :eats ?h . "
                     "FILTER NOT EXISTS { ?q :eats ?h . FILTER(?q != ?p) } }"),
    "uncontrolled": "SELECT ?h WHERE { ?h a :Herbivore . FILTER NOT EXISTS { ?p :eats ?h } }",
    "exposed": ("SELECT DISTINCT ?p WHERE { ?h a :Herbivore . ?h :eats ?p . ?p a :Producer . "
                "FILTER NOT EXISTS { ?q :eats ?h } }"),
    "cut_off": ("SELECT ?x WHERE { { ?x a :Carnivore } UNION { ?x a :Herbivore } "
                "FILTER NOT EXISTS { ?x :eatsIndirectly ?p . ?p a :Producer } }"),
}


def build_graph(kb) -> Graph:
    g = Graph()
    g.parse(data=TBOX, format="turtle")
    for s in kb.species.values():
        node = E[s.name]
        g.add((node, RDF.type, E[KIND_CLASS[s.kind]]))
        g.add((node, E.scientificName, _lit(s.scientific)))
        if s.habitat:
            g.add((E[s.habitat], RDF.type, E.Habitat))
            g.add((node, E.livesIn, E[s.habitat]))
    for a, b in kb.pairs():
        g.add((E[a], E.eats, E[b]))
    return g


def _lit(text):
    from rdflib import Literal
    return Literal(text)


def reason(kb) -> Graph:
    """Build the ontology for a knowledge base and run the OWL 2 RL reasoner."""
    g = build_graph(kb)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g


def _local(term) -> str:
    return str(term).split("#")[-1]


def select(g: Graph, query: str) -> List[tuple]:
    prefix = "PREFIX : <%s> " % NS
    return [tuple(_local(v) for v in row) for row in g.query(prefix + query)]


def violations(g: Graph) -> List[Tuple[str, str, str]]:
    """Individuals typed with two disjoint classes after reasoning: (individual, class, class)."""
    out = []
    for a, b in DISJOINT:
        for x in g.subjects(RDF.type, E[a]):
            if (x, RDF.type, E[b]) in g:
                out.append((_local(x), a, b))
    return sorted(set(out))


def serialize(kb, path: Path, fmt: str = "turtle") -> None:
    build_graph(kb).serialize(destination=str(path), format=fmt)
