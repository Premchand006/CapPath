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
import os
import tempfile
import threading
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
        try:
            self.client = anthropic.Anthropic()   # credentials: ANTHROPIC_API_KEY or an `ant auth login` profile
        except (anthropic.AnthropicError, TypeError) as exc:
            raise LLMUnavailable(f"could not create the Claude client ({exc}). "
                                 "Run `ant auth login` or set ANTHROPIC_API_KEY.") from exc
        self.model = model
        self.effort = effort

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        anthropic = self._anthropic
        try:
            response = self._create(system, user, schema)
        except anthropic.AuthenticationError as exc:
            raise LLMUnavailable("Claude rejected the credentials. Run `ant auth login` or set ANTHROPIC_API_KEY.") from exc
        except anthropic.RateLimitError as exc:
            raise LLMUnavailable("still rate limited after the SDK's retries; try again later "
                                 "(answers so far are cached, so a rerun resumes).") from exc
        except anthropic.APIStatusError as exc:
            raise LLMUnavailable(f"Claude API error {exc.status_code}: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMUnavailable(f"could not reach the Claude API: {exc}") from exc
        except TypeError as exc:   # the SDK raises this when it finds no credentials at request time
            raise LLMUnavailable(f"no Claude credentials ({exc}). Run `ant auth login` or set ANTHROPIC_API_KEY.") from exc
        if response.stop_reason == "refusal":
            raise LLMUnavailable(f"model refused: {getattr(response.stop_details, 'category', None)}")
        if response.stop_reason == "max_tokens":
            raise LLMUnavailable("response truncated at max_tokens")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise LLMUnavailable(f"response had no text block (stop_reason={response.stop_reason})")
        try:
            out = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMUnavailable(f"response was not valid JSON: {exc}") from exc
        # With server-side fallbacks another model may have answered; record it so results are attributable.
        out["_served_by"] = getattr(response, "model", self.model)
        return out

    def _create(self, system: str, user: str, schema: dict):
        return self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            cache_control={"type": "ephemeral"},     # the system prompt (atlas vocabulary) is stable across tasks
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )


class CachedBackend:
    """Wraps a backend with an on-disk cache so runs are reproducible and not re-billed."""

    def __init__(self, inner: JSONBackend | None = None, path: Path = CACHE_PATH):
        self._inner = inner
        self.path = path
        self._lock = threading.Lock()   # the web explorer serves requests on several threads
        try:
            self.cache: dict = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        except json.JSONDecodeError as exc:
            raise LLMUnavailable(f"{path} is not valid JSON ({exc}); move it aside to start a fresh cache") from exc

    @property
    def model(self) -> str:
        return self._inner.model if self._inner else MODEL

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        key = hashlib.sha256(json.dumps([self.model, system, user, schema], sort_keys=True).encode()).hexdigest()
        with self._lock:
            if key in self.cache:
                return self.cache[key]
            if self._inner is None:
                self._inner = AnthropicBackend()
            inner = self._inner
        result = inner.complete_json(system, user, schema)   # network call outside the lock
        with self._lock:
            self.cache[key] = result
            self._save()
        return result

    def _save(self) -> None:
        """Write to a temp file, then atomically replace, so an interrupted write never corrupts the cache."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".llm_cache.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.cache, f, indent=1, sort_keys=True)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


_default: JSONBackend | None = None
_default_lock = threading.Lock()


def default_backend() -> JSONBackend:
    global _default
    with _default_lock:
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

def _squash(s: str) -> str:
    return " ".join(s.lower().replace("\u2019", "'").split())


def quoted_in(quote: str, text: str) -> bool:
    """True if the quote occurs in the request (case- and whitespace-insensitive). Empty quotes never count."""
    q = _squash(quote).strip(" .,;:!?\"'")
    return bool(q) and q in _squash(text)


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
    # Admission policy: the LLM may only ADD facts/requirements, each backed by a quote that really occurs in
    # the request. Anything else is refused and recorded, so the refusal rate can be reported.
    for f in out.get("facts", []):
        k, quote = f.get("property"), f.get("quote", "")
        if k not in atlas.properties or k in contract.facts:
            continue
        if not quoted_in(quote, text):
            contract.rejected.append(f"fact {k}={str(f.get('value')).lower()}: quote {quote!r} not in the request")
            continue
        contract.facts[k] = f["value"]
        contract.triggers[k] = f'LLM: "{quote}"'
    for r in out.get("requirements", []):
        p, quote = r.get("property"), r.get("quote", "")
        if p not in atlas.properties or p in contract.requirements:
            continue
        if not quoted_in(quote, text):
            contract.rejected.append(f"requirement {p}: quote {quote!r} not in the request")
            continue
        contract.requirements[p] = "stated by user"
        contract.triggers[p] = f'LLM: "{quote}"'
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
