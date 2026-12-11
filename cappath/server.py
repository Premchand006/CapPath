"""Local web explorer: `cappath serve` then open http://127.0.0.1:8765

Endpoints (JSON):
    GET /api/query?q=...&mode=M3[&fact=name=true][&require=prop]
    GET /api/entity?id=...
    GET /api/compare?a=...&b=...
    GET /api/catalog            concepts, algorithms, APIs, properties (for browsing and autocomplete)
Bound to 127.0.0.1 only: this is a local research tool, not a public service.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .atlas import Atlas
from .intent import parse_intent
from .report import render_json
from .tracer import trace

STATIC = Path(__file__).resolve().parent / "static" / "index.html"


def _entity_brief(atlas: Atlas, eid: str) -> dict:
    e = atlas.entity(eid)
    if e is None:
        return {"id": eid}
    d = {"id": eid, "kind": type(e).__name__}
    for k in ("name", "description", "summary", "signature", "library", "language", "doc_url"):
        if getattr(e, k, ""):
            d[k] = getattr(e, k)
    return d


TRACE_MODES = ("M2", "M3", "M5")   # modes that produce pathways the explorer can show


def parse_facts(items: list[str]) -> dict[str, bool]:
    """name=true|false, the same rule as the CLI. Anything else is an error, never a silent False."""
    facts = {}
    for f in items:
        k, _, v = f.partition("=")
        if not k or v.lower() not in ("true", "false"):
            raise ValueError(f"fact expects name=true|false, got '{f}'")
        facts[k] = v.lower() == "true"
    return facts


def query(atlas: Atlas, q: str, mode: str = "M3", facts=None, requirements=None) -> dict:
    if mode not in TRACE_MODES:
        raise ValueError(f"mode must be one of {', '.join(TRACE_MODES)}, got '{mode}'")
    if mode == "M5":
        from .llm import m5_contract
        contract = m5_contract(atlas, q, facts=facts, requirements=requirements)
    else:
        contract = parse_intent(q, atlas, facts=facts, requirements=requirements)
    report = trace(atlas, contract, check_conditions=mode in ("M3", "M5"))
    report.mode = mode
    data = json.loads(render_json(report))
    ids = {m["concept_id"] for m in data["contract"]["concepts"]}
    for t in data["traces"]:
        ids |= {t["concept"], t["algorithm"], t["core_api"]} | {s["api_id"] for s in t["steps"]}
    data["entities"] = {i: _entity_brief(atlas, i) for i in sorted(ids)}
    data["properties"] = {p.id: {"role": p.role, "description": p.description} for p in atlas.properties.values()}
    for t, tr in zip(data["traces"], report.traces()):
        t["realizes_status"] = tr.realizes.status
        t["implements_status"] = tr.implements.status
        t["fidelity"] = tr.realizes.fidelity
    return data


def entity(atlas: Atlas, eid: str) -> dict:
    e = atlas.entity(eid)
    if e is None:
        return {"error": f"No entity called '{eid}'."}
    rels = [{**asdict(r), "source_name": getattr(atlas.entity(r.source), "name", r.source),
             "target_name": getattr(atlas.entity(r.target), "name", r.target)} for r in atlas.by_entity.get(eid, [])]
    return {"kind": type(e).__name__, "entity": asdict(e), "relations": rels}


def compare(atlas: Atlas, a: str, b: str) -> dict:
    ea, eb = atlas.entity(a), atlas.entity(b)
    if ea is None or eb is None:
        return {"error": "Choose two existing algorithms or APIs to compare."}
    fields = ("requires", "guarantees", "breaks", "lacks")
    return {"a": _entity_brief(atlas, a), "b": _entity_brief(atlas, b),
            "relations": [asdict(r) for r in atlas.comparative_relations(a, b)],
            "claims": {f: {"a": getattr(ea, f, []), "b": getattr(eb, f, [])} for f in fields}}


def catalog(atlas: Atlas) -> dict:
    return {
        "concepts": [{"id": c.id, "name": c.name, "domain": c.domain} for c in atlas.concepts.values()],
        "algorithms": [{"id": a.id, "name": a.name, "domain": a.domain} for a in atlas.algorithms.values()],
        "apis": [{"id": a.id, "library": a.library} for a in atlas.apis.values()],
        "properties": [{"id": p.id, "role": p.role, "description": p.description} for p in atlas.properties.values()],
    }


def make_handler(atlas: Atlas):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, data, code=200):
            self._send(code, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            url = urlparse(self.path)
            qs = parse_qs(url.query)
            one = lambda k, d="": qs.get(k, [d])[0]
            try:
                if url.path in ("/", "/index.html"):
                    self._send(200, STATIC.read_bytes(), "text/html; charset=utf-8")
                elif url.path == "/api/query":
                    facts = parse_facts(qs.get("fact", []))
                    self._json(query(atlas, one("q"), one("mode", "M3"), facts or None, qs.get("require") or None))
                elif url.path == "/api/entity":
                    self._json(entity(atlas, one("id")))
                elif url.path == "/api/compare":
                    self._json(compare(atlas, one("a"), one("b")))
                elif url.path == "/api/catalog":
                    self._json(catalog(atlas))
                else:
                    self._json({"error": "Not found."}, 404)
            except Exception as exc:  # report to the page instead of dropping the connection
                self._json({"error": f"{type(exc).__name__}: {exc}"}, 400)

        def log_message(self, *args):
            pass

    return Handler


def serve(atlas: Atlas, port: int = 8765) -> None:
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(atlas))
    print(f"CapPath explorer on http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
