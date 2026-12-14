"""Unit tests (standard library unittest).   python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kb import KnowledgeBase, UnknownSpeciesError, ask, assert_link, derive, predict_return, ranking, remove_species  # noqa: E402
from kb.engines import ENGINES  # noqa: E402
from kb.rules import Engine, R  # noqa: E402


class KnowledgeBaseTests(unittest.TestCase):
    def setUp(self):
        self.kb = KnowledgeBase.load()

    def test_sizes(self):
        self.assertEqual(len(self.kb.species), 15)
        self.assertEqual(len(self.kb.links), 27)

    def test_without_does_not_mutate(self):
        smaller = self.kb.without(["wolf"])
        self.assertIn("wolf", self.kb.species)
        self.assertNotIn("wolf", smaller.species)
        self.assertFalse(any("wolf" in (l.eater, l.eaten) for l in smaller.links))

    def test_unknown_species(self):
        with self.assertRaises(UnknownSpeciesError):
            self.kb.without(["bear"])


class RuleEngineTests(unittest.TestCase):
    def setUp(self):
        self.kb = KnowledgeBase.load()

    def test_apex(self):
        self.assertEqual(derive(self.kb).names("apex"), {"wolf", "cougar", "eagle"})

    def test_transitive_closure(self):
        got = {b for a, b in derive(self.kb).get("eatsIndirectly") if a == "wolf"}
        self.assertEqual(got, set("aspen beaver bison coyote elk grass mule_deer pronghorn sagebrush vole willow".split()))

    def test_negation_must_target_earlier_stratum(self):
        bad = R("bad", ("p", "?x"), ("q", "?x"), ("not", ("p", "?x")))
        with self.assertRaises(ValueError):
            Engine([[bad]])

    def test_explanation_names_the_rule(self):
        text = "\n".join(derive(self.kb.without(["wolf"])).explain("uncontrolled", "elk"))
        self.assertIn("uncontrolled", text)


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.kb = KnowledgeBase.load()

    def test_remove_wolf(self):
        r = remove_species(self.kb, ["wolf"])
        self.assertEqual((set(r.released), set(r.exposed), r.impact), ({"beaver", "bison"}, {"aspen", "grass", "willow"}, 5))

    def test_remove_vole_cuts_off_the_fox_only(self):
        r = remove_species(self.kb, ["vole"])
        self.assertEqual(set(r.cut_off), {"red_fox"})

    def test_redundancy_wolf_and_cougar(self):
        """Elk and mule deer are controlled by two predators: only removing both releases them."""
        self.assertNotIn("elk", remove_species(self.kb, ["wolf"]).released)
        self.assertEqual(remove_species(self.kb, ["wolf", "cougar"]).impact, 8)

    def test_reject_carnivore_eating_plant(self):
        r = assert_link(self.kb, "wolf", "aspen")
        self.assertFalse(r.accepted)
        self.assertTrue(r.engines_agree)

    def test_accept_carnivore_eating_animal(self):
        self.assertTrue(assert_link(self.kb, "wolf", "coyote").accepted)

    def test_ranking_is_sorted(self):
        impacts = [r["impact"] if isinstance(r, dict) else r.impact for r in ranking(self.kb)]
        self.assertEqual(impacts, sorted(impacts, reverse=True))

    def test_predict_return_has_every_species(self):
        self.assertEqual(set(predict_return(self.kb, "wolf")), set(self.kb.species) - {"wolf"})


class CrossEngineTests(unittest.TestCase):
    def test_engines_agree_on_baseline_and_variants(self):
        base = KnowledgeBase.load()
        for kb in (base, base.without(["wolf"]), base.without(["vole"]), base.with_link("wolf", "aspen")):
            for q in ("apex", "uncontrolled", "exposed", "cut_off"):
                answers = [frozenset(getattr(e, q)(kb)) for e in ENGINES]
                self.assertEqual(len(set(answers)), 1, (q, answers))
            self.assertEqual(len({bool(e.violations(kb)) for e in ENGINES}), 1)


if __name__ == "__main__":
    unittest.main()
