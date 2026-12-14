"""Performance benchmark on synthetic random food webs.

    python evaluation/benchmark.py

For each size n, a random web is built (20% producers, 40% herbivores, 40% carnivores,
herbivores eat plants, carnivores eat animals, 2 to 3 links per consumer, fixed seed).
Each engine answers the same question set (apex, uncontrolled, exposed, cut_off, competes,
sole_control). Reported: median time over 3 runs, agreement between engines, and the
number of ground clauses a propositional encoding of the "eats" relation would need (n*(n-1)).
"""
from __future__ import annotations

import csv
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from kb import KnowledgeBase, Link, Species  # noqa: E402
from kb.engines import ENGINES  # noqa: E402

SIZES = (10, 25, 50, 100)
RESULTS = ROOT / "results"
QUESTIONS = ("apex", "uncontrolled", "exposed", "cut_off", "competes", "sole_control")


def random_web(n: int, seed: int = 7) -> KnowledgeBase:
    rng = random.Random(seed + n)
    n_p, n_h = max(2, n // 5), max(2, 2 * n // 5)
    kinds = ["producer"] * n_p + ["herbivore"] * n_h + ["carnivore"] * (n - n_p - n_h)
    species = [Species("s%03d" % i, k, "", "") for i, k in enumerate(kinds)]
    plants = [s.name for s in species if s.kind == "producer"]
    animals = [s.name for s in species if s.kind != "producer"]
    links = []
    for s in species:
        pool = plants if s.kind == "herbivore" else animals if s.kind == "carnivore" else []
        pool = [p for p in pool if p != s.name]
        for t in rng.sample(pool, min(len(pool), rng.randint(2, 3))):
            links.append(Link(s.name, t, "synthetic", ""))
    return KnowledgeBase(species, links)


def answer(engine, kb) -> tuple:
    return tuple(repr(sorted(getattr(engine, q)(kb))) for q in QUESTIONS)


def bench(engine, kb, runs: int = 3):
    times, out = [], None
    for _ in range(runs):
        fresh = KnowledgeBase(list(kb.species.values()), list(kb.links))  # defeats the one-entry cache
        t0 = time.perf_counter()
        out = answer(engine, fresh)
        times.append(time.perf_counter() - t0)
    return statistics.median(times), out


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    rows = []
    for n in SIZES:
        kb = random_web(n)
        outs = {}
        row = {"n": n, "links": len(kb.links), "propositional_clauses": n * (n - 1)}
        for e in ENGINES:
            sec, outs[e.name] = bench(e, kb)
            row[e.name + "_ms"] = round(sec * 1000, 1)
        row["engines_agree"] = len(set(outs.values())) == 1
        rows.append(row)
        print(row)
    with open(RESULTS / "performance.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for e, color in zip(ENGINES, ("#1F6F5C", "#E8A838", "#5B6770")):
        ax.plot([r["n"] for r in rows], [r[e.name + "_ms"] for r in rows], marker="o", label=e.name, color=color, linewidth=2)
    ax.set_xlabel("species in the food web")
    ax.set_ylabel("time for 6 questions (ms, log scale)")
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.grid(alpha=.3)
    ax.legend(frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(RESULTS / "performance.png", dpi=160)


if __name__ == "__main__":
    main()
