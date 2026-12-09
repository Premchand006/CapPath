"""CapPath: an explainable computational capability atlas (research prototype).

    from cappath import load_atlas, parse_intent, trace
    atlas = load_atlas()
    report = trace(atlas, parse_intent("estimate the dominant frequency of a sampled signal", atlas))
"""
from .atlas import Atlas, AtlasError, load_atlas
from .intent import IntentContract, parse_intent
from .tracer import DiscoveryReport, trace

__all__ = ["Atlas", "AtlasError", "load_atlas", "IntentContract", "parse_intent", "DiscoveryReport", "trace"]
__version__ = "0.1.0"
