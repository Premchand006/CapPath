"""Optional LLM systems for the benchmark (need the `anthropic` package and credentials).

    M4  LLM alone. The model sees the request plus the same atlas API documentation the other systems
        use, and returns ranked API ids (or abstains). It answers "why not just ask an LLM?".
    M5  LLM proposes, atlas decides. The model only translates the request into an intent contract
        (concepts, facts, requirements) drawn from the atlas vocabulary; CP-CAT then does all the
        checking. Lexical extraction is kept and the LLM can only *add* to it.

Every response is cached in bench/.llm_cache.json keyed by model + prompt, so a benchmark run can be
repeated without new API calls and the exact outputs can be inspected. Delete the file to re-query.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Protocol

from .atlas import Atlas
from .intent import ConceptMatch, IntentContract, parse_intent

MODEL = "claude-opus-5-5"
CACHE_PATH = Path(__file__).resolve().parent.parent / "bench" / ".llm_cache.json"


class LLMUnavailable(RuntimeError):
    pass


class JSONBackend(Protocol):
    model: str

    def complete_json(self, system: str, user: str, schema: dict) -> dict: ...


class AnthropicBackend:
    """Claude via the official SDK, with JSON-schema structured output."""

    def __init__(self, model: str = MODEL, effort: str = "medium"):
        try:
            import anthropic
        except ImportError as exc:
            raise LLMUnavailable("M4/M5 need the anthropic package: pip install anthropic") from exc
        self._anthropic = anthropic
        self.client = anthropic.Anthropic()   # credentials: ANTHROPIC_API_KEY or an `ant auth login` profile
        self.model = model
        self.effort = effort

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            cache_control={"type": "ephemeral"},     # the system prompt (atlas vocabulary) is stable across tasks
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
        if response.stop_reason == "refusal":
            raise LLMUnavailable(f"model refused: {getattr(response.stop_details, 'category', None)}")
        if response.stop_reason == "max_tokens":
            raise LLMUnavailable("response truncated at max_tokens")
        text = next(b.text for b in response.content if b.type == "text")
        return json.loads(text)


class CachedBackend:
    """Wraps a backend with an on-disk cache so runs are reproducible and not re-billed."""

    def __init__(self, inner: JSONBackend | None = None, path: Path = CACHE_PATH):
        self._inner = inner
        self.path = path
        self.cache: dict = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    @property
    def model(self) -> str:
        return self._inner.model if self._inner else MODEL

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        key = hashlib.sha256(json.dumps([self.model, system, user, schema], sort_keys=True).encode()).hexdigest()
        if key not in self.cache:
            if self._inner is None:
                self._inner = AnthropicBackend()
            self.cache[key] = self._inner.complete_json(system, user, schema)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.cache, indent=1, sort_keys=True), encoding="utf-8")
        return self.cache[key]


_default: JSONBackend | None = None


def default_backend() -> JSONBackend:
    global _default
    if _default is None:
        _default = CachedBackend()
    return _default


def set_backend(backend: JSONBackend | None) -> None:
    """Swap the backend (tests use a fake one)."""
    global _default
    _default = backend


# ------------------------------------------------------------------------------------------- M4

def _api_catalog(atlas: Atlas) -> str:
    lines = []
    for a in sorted(atlas.apis.values(), key=lambda a: a.id):
        if not a.helper:
            lines.append(f"- {a.id} [{a.library}, {a.language}]: {a.summary}")
    return "\n".join(lines)


def m4_recommend(atlas: Atlas, text: str, backend: JSONBackend | None = None, k: int = 5) -> tuple[list[str], str]:
    """Return (ranked API ids, gap) where gap is 'none' or one of the gap kinds the model chose."""
    backend = backend or default_backend()
    ids = sorted(a.id for a in atlas.apis.values() if not a.helper)
    system = (
        "You help developers discover existing library functions for a computational task. You may only "
        "recommend functions from this catalogue:\n\n" + _api_catalog(atlas) + "\n\n"
        "Recommend the functions that correctly satisfy everything the request asks for, best first, at most "
        f"{k}. Do not recommend a function that would violate a stated requirement. If no catalogue function "
        "satisfies the request, recommend none and say why: 'requirement_conflict' (the requirements "
        "contradict each other in principle), 'implementation_gap' (the concept is covered but no listed "
        "function meets every requirement), 'evidence_gap' (candidates exist but none is guaranteed to meet a "
        "requirement), or 'coverage_gap' (the task is outside this catalogue)."
    )
    schema = {
        "type": "object",
        "properties": {
            "recommended": {"type": "array", "items": {"type": "string", "enum": ids}},
            "gap": {"type": "string", "enum": ["none", "requirement_conflict", "implementation_gap",
                                               "evidence_gap", "coverage_gap"]},
        },
        "required": ["recommended", "gap"],
        "additionalProperties": False,
    }
    out = backend.complete_json(system, text, schema)
    recs = [r for r in out.get("recommended", []) if r in atlas.apis][:k]
    return recs, out.get("gap", "none") if not recs else "none"


# ------------------------------------------------------------------------------------------- M5

def _vocabulary(atlas: Atlas) -> str:
    concepts = "\n".join(f"- {c.id}: {c.name}. {c.description}" for c in sorted(atlas.concepts.values(), key=lambda c: c.id))
    facts = "\n".join(f"- {p.id}: {p.description}" for p in sorted(atlas.properties.values(), key=lambda p: p.id) if p.role == "fact")
    reqs = "\n".join(f"- {p.id}: {p.description}" for p in sorted(atlas.properties.values(), key=lambda p: p.id) if p.role == "requirement")
    return f"CONCEPTS\n{concepts}\n\nFACTS (true/false statements about the user's data or situation)\n{facts}\n\n" \
           f"REQUIREMENTS (behaviour the user demands)\n{reqs}"


def m5_contract(atlas: Atlas, text: str, backend: JSONBackend | None = None,
                facts=None, requirements=None) -> IntentContract:
    """Lexical contract, extended with what the LLM reads from the request. The LLM never decides validity."""
    backend = backend or default_backend()
    system = (
        "Translate a developer's description of a computational task into a structured intent, using only "
        "this vocabulary:\n\n" + _vocabulary(atlas) + "\n\n"
        "Rules: choose the concept(s) the task is about (none if it is outside this list). Record a fact only "
        "if the request states or clearly implies it, with its truth value. Record a requirement only if the "
        "user demands it. Never add requirements the user did not ask for. For each item, quote the words "
        "of the request that support it."
    )
    fact_ids = sorted(p.id for p in atlas.properties.values() if p.role == "fact")
    req_ids = sorted(p.id for p in atlas.properties.values() if p.role == "requirement")
    schema = {
        "type": "object",
        "properties": {
            "concepts": {"type": "array", "items": {"type": "string", "enum": sorted(atlas.concepts)}},
            "facts": {"type": "array", "items": {
                "type": "object",
                "properties": {"property": {"type": "string", "enum": fact_ids}, "value": {"type": "boolean"},
                               "quote": {"type": "string"}},
                "required": ["property", "value", "quote"], "additionalProperties": False}},
            "requirements": {"type": "array", "items": {
                "type": "object",
                "properties": {"property": {"type": "string", "enum": req_ids}, "quote": {"type": "string"}},
                "required": ["property", "quote"], "additionalProperties": False}},
        },
        "required": ["concepts", "facts", "requirements"],
        "additionalProperties": False,
    }
    out = backend.complete_json(system, text, schema)

    contract = parse_intent(text, atlas, facts=facts, requirements=requirements)
    llm_facts = {f["property"]: f["value"] for f in out.get("facts", []) if f.get("property") in atlas.properties}
    for k, v in llm_facts.items():
        if k not in contract.facts:
            contract.facts[k] = v
            contract.triggers[k] = f'LLM: "{next(f["quote"] for f in out["facts"] if f["property"] == k)}"'
    for r in out.get("requirements", []):
        p = r.get("property")
        if p in atlas.properties and p not in contract.requirements:
            contract.requirements[p] = "stated by user"
            contract.triggers[p] = f'LLM: "{r.get("quote", "")}"'
    known = {m.concept_id for m in contract.concepts}
    for cid in out.get("concepts", []):
        if cid in atlas.concepts and cid not in known:
            contract.concepts.append(ConceptMatch(cid, 1.0, "LLM interpretation"))

    contract.facts = atlas.close_facts(contract.facts)
    stated = {r for r, o in contract.requirements.items() if not o.startswith("implied")}
    for r, origin in atlas.expand_requirements(stated, contract.facts).items():
        contract.requirements.setdefault(r, origin)
    contract.ambiguous = len({atlas.concepts[m.concept_id].domain for m in contract.concepts}) > 1
    return contract
