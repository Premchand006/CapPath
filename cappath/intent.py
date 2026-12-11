"""Stage 1-2 of CP-CAT: turn a natural-language request into an Intent Contract I = (G, X, Y, C, H)
and ground it to atlas concepts.

The parser is lexical and deliberately transparent: every fact or requirement it extracts records
the phrase that triggered it, so a user can see (and correct) exactly what was understood.
It never invents a requirement that no phrase supports. An LLM front-end could later replace
`parse_intent`, but it would only *propose* a contract; the atlas still decides validity.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .atlas import Atlas
from .text import content_tokens, find_phrase, tokens

GROUND_THRESHOLD = 0.70     # minimum score to ground a concept (3 of 4 phrase words, scattered, = 0.71)
AMBIGUITY_MARGIN = 0.25     # concepts within this of the best score are kept as interpretations

PREFERENCE_PHRASES = {
    "prefer_low_memory": ["low memory", "limited memory", "memory budget", "memory constrained", "little ram"],
    "prefer_language:python": ["python", "numpy", "scipy"],
    "prefer_language:c": ["in c", "c code", "c library", "embedded c", "firmware"],
}


@dataclass
class ConceptMatch:
    concept_id: str
    score: float
    phrase: str


@dataclass
class IntentContract:
    text: str
    facts: dict[str, bool] = field(default_factory=dict)               # X: input/context characteristics
    requirements: dict[str, str] = field(default_factory=dict)         # C: hard constraints -> origin
    preferences: set[str] = field(default_factory=set)                 # H: soft preferences
    concepts: list[ConceptMatch] = field(default_factory=list)         # G: grounded goals
    triggers: dict[str, str] = field(default_factory=dict)             # property -> phrase that set it
    ambiguous: bool = False
    rejected: list[str] = field(default_factory=list)                  # LLM proposals refused by the admission policy


def ground_concepts(text: str, atlas: Atlas) -> list[ConceptMatch]:
    q_seq = tokens(text)
    q_set = set(content_tokens(text))
    best: dict[str, ConceptMatch] = {}
    for c in atlas.concepts.values():
        for phrase in c.phrases:
            p_tokens = content_tokens(phrase)
            if not p_tokens:
                continue
            if find_phrase(q_seq, tokens(phrase)):
                score = 1.0 + 0.02 * len(p_tokens)          # exact phrase; longer phrases slightly preferred
            else:
                score = 0.95 * sum(t in q_set for t in p_tokens) / len(p_tokens)   # scattered words < exact phrase
                if len(p_tokens) == 1:
                    score = 0.0                            # single words must match exactly (handled above)
            if score > best.get(c.id, ConceptMatch(c.id, 0.0, "")).score:
                best[c.id] = ConceptMatch(c.id, round(score, 3), phrase)
    matches = sorted((m for m in best.values() if m.score >= GROUND_THRESHOLD), key=lambda m: (-m.score, m.concept_id))
    if not matches:
        return []
    if matches[0].score >= 1.0:
        # An exact phrase match exists: scattered-word matches are not credible competing interpretations.
        matches = [m for m in matches if m.score >= 1.0]
    top = matches[0].score
    return [m for m in matches if m.score >= top - AMBIGUITY_MARGIN]


def parse_intent(text: str, atlas: Atlas, facts: dict[str, bool] | None = None,
                 requirements: list[str] | None = None, preferences: list[str] | None = None) -> IntentContract:
    contract = IntentContract(text=text)
    seq = tokens(text)
    used: set[int] = set()

    # Longest phrases first, negatives before positives on ties, and a matched span cannot be reused:
    # "non-differentiable" must not also count as "differentiable", "twice differentiable" (a
    # requirement on an interpolant) must not count as a fact about an objective.
    candidates = [(len(tokens(ph)), polarity is False, p, ph, polarity)
                  for p in atlas.properties.values()
                  for polarity, phrases in ((False, p.phrases_false), (True, p.phrases_true))
                  for ph in phrases]
    candidates.sort(key=lambda c: (-c[0], not c[1], c[2].id, c[3]))
    claimed: dict[tuple[int, int], str] = {}   # span -> phrase that claimed it
    contract.concepts = ground_concepts(text, atlas)
    grounded = {m.concept_id for m in contract.concepts}
    for _, _, p, phrase, polarity in candidates:
        if p.id in contract.triggers:
            continue
        # Concept-scoped vocabulary: "monotonic" means shape preservation for an interpolant, not for
        # a correlation. When we know the topic and it is not in scope, the phrase is not this property.
        if p.applies_to and grounded and not grounded & set(p.applies_to):
            continue
        span = find_phrase(seq, tokens(phrase), used)
        if not span:
            # The very same phrase may legitimately set several properties ("sampled at" -> rate known + uniform).
            again = find_phrase(seq, tokens(phrase))
            if again is None or claimed.get(again) != phrase:
                continue
            span = again
        claimed[span] = phrase
        used.update(range(*span))
        if p.role == "fact":
            contract.facts[p.id] = polarity
        elif polarity:
            contract.requirements[p.id] = "stated by user"
        contract.triggers[p.id] = phrase

    for pref, phrases in PREFERENCE_PHRASES.items():
        if any(find_phrase(seq, tokens(ph)) for ph in phrases):
            contract.preferences.add(pref)

    # Explicit structured input overrides text extraction.
    for k, v in (facts or {}).items():
        contract.facts[k] = v
        contract.triggers[k] = "given explicitly"
    for r in requirements or []:
        contract.requirements[r] = "given explicitly"
        contract.triggers[r] = "given explicitly"
    contract.preferences.update(preferences or [])

    unknown = [k for k in list(contract.facts) + list(contract.requirements) if k not in atlas.properties]
    if unknown:
        raise ValueError(f"unknown properties: {', '.join(unknown)}")

    contract.facts = atlas.close_facts(contract.facts)
    explicit = {r for r, origin in contract.requirements.items()}
    origins = atlas.expand_requirements(explicit, contract.facts)
    for r, origin in origins.items():
        contract.requirements.setdefault(r, origin)

    domains = {atlas.concepts[m.concept_id].domain for m in contract.concepts}
    contract.ambiguous = len(domains) > 1
    return contract
