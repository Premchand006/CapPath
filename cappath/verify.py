"""Check atlas API claims against the libraries actually installed.

This is a *symbol-level* check: it confirms that a Python symbol exists in the installed version
and reports its real signature. It does not verify behavioural claims (guarantees/breaks); those
still need documentation review, tests or expert review.
"""
from __future__ import annotations

import importlib
import inspect
from dataclasses import dataclass

from .atlas import Atlas


@dataclass
class SymbolCheck:
    api_id: str
    status: str          # found | missing | not_checkable | library_unavailable
    version: str = ""
    signature: str = ""
    detail: str = ""


def resolve(symbol: str):
    parts = symbol.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except ImportError:
            continue
        for attr in parts[i:]:
            obj = getattr(obj, attr)
        return obj
    raise ImportError(symbol)


def verify_symbols(atlas: Atlas) -> list[SymbolCheck]:
    results = []
    for api in sorted(atlas.apis.values(), key=lambda a: a.id):
        if api.language != "python" or not api.symbol:
            results.append(SymbolCheck(api.id, "not_checkable", detail=f"{api.library} ({api.language})"))
            continue
        top = api.symbol.split(".")[0]
        try:
            mod = importlib.import_module(top)
        except ImportError:
            results.append(SymbolCheck(api.id, "library_unavailable", detail=f"{top} not installed"))
            continue
        version = getattr(mod, "__version__", "")
        try:
            obj = resolve(api.symbol)
        except (ImportError, AttributeError) as exc:
            results.append(SymbolCheck(api.id, "missing", version, detail=str(exc)))
            continue
        try:
            sig = f"{api.symbol}{inspect.signature(obj)}"
        except (TypeError, ValueError):
            sig = ""
        results.append(SymbolCheck(api.id, "found", version, sig))
    return results
