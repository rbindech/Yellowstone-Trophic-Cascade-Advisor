# Yellowstone Trophic Cascade Advisor

A knowledge-based system on one real domain: the Yellowstone food web before and after the return of wolves.
Three independent reasoning engines answer the same questions and are cross-checked.

| Engine | KR technique | Code |
|---|---|---|
| rules | Datalog-style rules with negation as failure, stratified, with explanations | `kb/rules.py` |
| ontology | OWL 2 RL ontology, reasoner (owlrl), SPARQL | `kb/ontology.py` |
| graph | Directed graph analysis (NetworkX) | `kb/graph.py` |

## Run (Python 3.9+)

```bash
./run.sh setup          # creates .venv and installs requirements.txt
./run.sh test           # 15 unit tests
./run.sh eval           # 49 test cases, literature check, benchmark -> evaluation/results/
./run.sh web            # http://127.0.0.1:8000
./run.sh cli remove wolf
./run.sh cli assert wolf aspen
./run.sh cli ask indirect wolf
./run.sh cli rank
./run.sh export         # exports/: .ttl and .owl (Protégé), .pl (Prolog), .cypher (Neo4j)
```

## Layout

```
data/        species.csv, eats.csv (with evidence level and source id), sources.csv
kb/          model, rules, ontology, graph, engines, scenarios, render, export
app/         service (shared logic), cli, web (standard library server + static page)
evaluation/  cases.csv, literature.csv, run_evaluation.py, benchmark.py, results/
tests/       unit tests
exports/     generated files for Protégé, Prolog, Neo4j
```

## Limits to know

- 15 species and 27 links: a teaching-size model, not an ecological simulation.
- The model is structural: it says who loses a predator or food, not by how much a population changes.
- Links carry an evidence level. `general`, `simplified` and `indirect` links are weakly backed; S14 (red fox diet) is a news feature.
- `exports/yellowstone.pl` and `.cypher` are generated but were not executed in SWI-Prolog or Neo4j.
