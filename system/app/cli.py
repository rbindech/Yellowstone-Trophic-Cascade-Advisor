"""Command line interface.

    python -m app.cli remove wolf
    python -m app.cli remove willow aspen
    python -m app.cli assert wolf aspen
    python -m app.cli ask apex | competes | sole_control | indirect wolf
    python -m app.cli rank
"""
from __future__ import annotations

import argparse
import sys

from kb import UnknownSpeciesError
from . import service


def _print_removal(r):
    print("Removed        :", ", ".join(r["removed"]))
    print("Released       :", ", ".join(r["released"]) or "-")
    print("Exposed plants :", ", ".join(r["exposed"]) or "-")
    print("Cut off        :", ", ".join(r["cut_off"]) or "-")
    print("Impact         : %d (%s)" % (r["impact"], r["mechanism"]))
    if r["explanation"]:
        print("\nWhy:")
        for line in r["explanation"]:
            print("  " + line)


def _print_assert(r):
    print("%s eats %s -> %s" % (r["eater"], r["eaten"], "ACCEPTED" if r["accepted"] else "REJECTED"))
    print(r["message"])
    for v in r["rule_violations"]:
        print("  rule engine :", v)
    for c in r["ontology_clashes"]:
        print("  ontology    :", c)
    print("Rule engine and ontology agree:", r["engines_agree"])
    for a, b in r["new_indirect"]:
        print("  new indirect link: %s -> %s" % (a, b))
    for p in r["new_competes"]:
        print("  new competition   : %s / %s" % p)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="app.cli", description="Yellowstone knowledge-based system")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("remove", help="what happens if these species disappear"); p.add_argument("species", nargs="+")
    p = sub.add_parser("assert", help="check a new feeding link against the natural laws"); p.add_argument("eater"); p.add_argument("eaten")
    p = sub.add_parser("ask", help="ask a question"); p.add_argument("what", choices=["apex", "competes", "sole_control", "indirect"]); p.add_argument("arg", nargs="?")
    sub.add_parser("rank", help="impact of removing each species")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "remove":
            _print_removal(service.run_remove(args.species))
        elif args.cmd == "assert":
            _print_assert(service.run_assert(args.eater, args.eaten))
        elif args.cmd == "ask":
            r = service.run_ask(args.what, args.arg)
            print("\n".join(r["result"]) or "(none)")
        else:
            for row in service.state()["ranking"]:
                print("%-8s %-10s impact %d  %s" % (row["species"], row["kind"], row["impact"], row["mechanism"]))
    except UnknownSpeciesError as e:
        print("Unknown species: %s" % e.args[0], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
