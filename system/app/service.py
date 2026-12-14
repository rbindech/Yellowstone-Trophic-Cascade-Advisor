"""Application layer shared by the CLI and the web app: knowledge base in, plain dicts out."""
from __future__ import annotations

from typing import Dict, List

from kb import KnowledgeBase, assert_link, ask, ranking, remove_species
from kb.render import render_svg

KB = KnowledgeBase.load()


def state() -> Dict:
    return {
        "species": [{"name": s.name, "kind": s.kind, "habitat": s.habitat, "scientific": s.scientific}
                    for s in sorted(KB.species.values(), key=lambda s: (s.kind, s.name))],
        "links": [{"eater": l.eater, "eaten": l.eaten, "evidence": l.evidence, "source": l.source} for l in KB.links],
        "svg": render_svg(KB),
        "ranking": ranking(KB),
    }


def run_remove(names: List[str]) -> Dict:
    res = remove_species(KB, names)
    out = res.to_dict()
    out["svg"] = render_svg(KB, removed=res.removed, released=res.released, exposed=res.exposed, cut_off=res.cut_off)
    return out


def run_assert(eater: str, eaten: str) -> Dict:
    res = assert_link(KB, eater, eaten)
    out = res.to_dict()
    out["svg"] = render_svg(KB, new_link=(eater, eaten), rejected=not res.accepted)
    return out


def run_ask(what: str, arg: str = None) -> Dict:
    return ask(KB, what, arg)
