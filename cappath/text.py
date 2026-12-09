"""Small, dependency-free text utilities: tokenising, light stemming, phrase matching, BM25.

Deliberately simple and deterministic, so experiments are reproducible and any gain
measured on the benchmark cannot come from a hidden language model.
"""
from __future__ import annotations

import math
import re
from collections import Counter

_IRREGULAR = {"matrices": "matrix", "indices": "index", "vertices": "vertex", "minimise": "minimize",
              "minimised": "minimize", "optimise": "optimize", "analyse": "analyze"}
_SUFFIXES = ("ings", "ing", "ions", "ion", "edly", "ied", "ies", "ed", "es", "s", "ly")

STOPWORDS = frozenset(
    "a an the of to in on for with and or i my me we our you your want need would like how do does "
    "is are it its this that these those from by be can could some there their them have has using "
    "use get way what which when where so then than also just into".split()
)


def stem(token: str) -> str:
    if token in _IRREGULAR:
        token = _IRREGULAR[token]
    for suf in _SUFFIXES:
        if token.endswith(suf) and len(token) - len(suf) >= 3:
            token = token[: -len(suf)] + ("y" if suf in ("ies", "ied") else "")
            break
    if len(token) >= 4 and token.endswith("e"):
        token = token[:-1]
    return token


def tokens(text: str) -> list[str]:
    """Lower-cased, stemmed tokens, stopwords kept (negations such as 'not'/'no' matter)."""
    return [stem(t) for t in re.findall(r"[a-z0-9]+", text.lower())]


def content_tokens(text: str) -> list[str]:
    return [stem(t) for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


def find_phrase(haystack: list[str], phrase: list[str], blocked: set[int] | None = None) -> tuple[int, int] | None:
    """Return the (start, end) span of the first contiguous occurrence of `phrase` not touching `blocked`."""
    n = len(phrase)
    if n == 0:
        return None
    for i in range(len(haystack) - n + 1):
        if haystack[i : i + n] == phrase and not (blocked and blocked.intersection(range(i, i + n))):
            return (i, i + n)
    return None


class BM25:
    """Okapi BM25 over a fixed list of documents (k1=1.5, b=0.75)."""

    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.docs = docs
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = (sum(self.len) / len(docs)) if docs else 0.0
        df: Counter = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for tf, length in zip(self.tf, self.len):
            s = 0.0
            for t in query:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / (self.avg or 1)))
            out.append(s)
        return out
