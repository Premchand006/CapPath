import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from cappath.server import make_handler


@pytest.fixture(scope="module")
def base(atlas):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(atlas))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.status, r.headers.get("Content-Type"), r.read()


def test_page_is_served(base):
    status, ctype, body = get(base + "/")
    assert status == 200 and "text/html" in ctype and b"CapPath" in body


def test_query_endpoint_returns_traces_entities_and_gap(base):
    _, _, body = get(base + "/api/query?q=Filter+a+streaming+signal+in+real+time+with+zero+phase+shift")
    d = json.loads(body)
    assert d["gap"]["kind"] == "requirement_conflict"
    assert d["traces"] and all(t["core_api"] in d["entities"] for t in d["traces"])


def test_entity_compare_catalog(base):
    d = json.loads(get(base + "/api/entity?id=alg.welch")[2])
    assert d["kind"] == "Algorithm" and d["relations"]
    d = json.loads(get(base + "/api/compare?a=alg.lu&b=alg.cholesky")[2])
    assert d["relations"][0]["relation"] == "EQUIVALENT_UNDER"
    d = json.loads(get(base + "/api/catalog")[2])
    assert len(d["concepts"]) >= 15


def test_unknown_entity_is_a_readable_error(base):
    d = json.loads(get(base + "/api/entity?id=nope")[2])
    assert "No entity" in d["error"]
