"""Knowledge base and reasoning engines for the Yellowstone trophic-cascade system."""
from .model import KnowledgeBase, Species, Link, UnknownSpeciesError, DATA_DIR
from .rules import derive
from .scenarios import remove_species, assert_link, ask, ranking, predict_return

__all__ = [
    "KnowledgeBase", "Species", "Link", "UnknownSpeciesError", "DATA_DIR",
    "derive", "remove_species", "assert_link", "ask", "ranking", "predict_return",
]
