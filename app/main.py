import os
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from opensearchpy import OpenSearch

"""Lexical Demo - Using keyword search"""

app = FastAPI(title="Document Search Demo")
templates = Jinja2Templates(directory="templates")


# -----------------------------
# OpenSearch configuration
# -----------------------------
OPENSEARCH_HOST = os.getenv("OPENSEARCH_HOST", "localhost")
OPENSEARCH_PORT = int(os.getenv("OPENSEARCH_PORT", "9200"))
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPENSEARCH_PASSWORD = os.getenv("OPENSEARCH_PASSWORD", "admin")
OPENSEARCH_USE_SSL = os.getenv("OPENSEARCH_USE_SSL", "false")
OPENSEARCH_VERIFY_CERTS = os.getenv("OPENSEARCH_VERIFY_CERTS", "false")
OPENSEARCH_INDEX = os.getenv("OPENSEARCH_INDEX", "documents")

client = OpenSearch(
    hosts=[{"host": OPENSEARCH_HOST, "port": OPENSEARCH_PORT}],
    http_auth=(OPENSEARCH_USER, OPENSEARCH_PASSWORD),
    use_ssl=False,
    verify_certs=False,
    ssl_assert_hostname=False,
    ssl_show_warn=False,
)


# -----------------------------
# Demo search chips
# -----------------------------
DEMO_TERMS = [
    "onboarding guide",
    "api authentication",
    "quarterly roadmap",
    "incident response",
    "design system",
]


# -----------------------------
# Query builders
# -----------------------------
def build_suggest_query(query: str, size: int = 5) -> dict[str, Any]:
    """
    Return a lightweight query for dropdown suggestions.
    """
    return {
        "size": size,
        "_source": ["title", "url", "snippet"],
        "query": {
            "multi_match": {
                "query": query,
                "fields": [
                    "title^4",
                    "snippet^2",
                    "keywords^3",
                    "body",
                ],
                "type": "best_fields",
                "operator": "or",
                "fuzziness": "AUTO",
            }
        },
        "highlight": {
            "pre_tags": [""],
            "post_tags": [""],
            "fields": {
                "title": {},
                "snippet": {"fragment_size": 120, "number_of_fragments": 1},
            },
        },
    }


def build_search_query(query: str, size: int = 10) -> dict[str, Any]:
    """
    Return the main search query for full results.
    """
    return {
        "size": size,
        "_source": ["title", "url", "snippet", "body"],
        "query": {
            "multi_match": {
                "query": query,
                "fields": [
                    "title^5",
                    "snippet^3",
                    "keywords^3",
                    "body",
                ],
                "type": "best_fields",
                "operator": "and",
                "fuzziness": "AUTO",
            }
        },
        "highlight": {
            "pre_tags": ["<mark>"],
            "post_tags": ["</mark>"],
            "fields": {
                "title": {},
                "snippet": {"fragment_size": 180, "number_of_fragments": 1},
                "body": {"fragment_size": 180, "number_of_fragments": 1},
            },
        },
    }


def build_fallback_query(query: str, size: int = 3) -> dict[str, Any]:
    """
    Softer fallback query if the main search returns no hits.
    """
    return {
        "size": size,
        "_source": ["title", "url", "snippet"],
        "query": {
            "multi_match": {
                "query": query,
                "fields": [
                    "title^3",
                    "snippet^2",
                    "keywords^2",
                    "body",
                ],
                "type": "most_fields",
                "operator": "or",
                "fuzziness": "AUTO",
            }
        },
    }


# -----------------------------
# Result shaping
# -----------------------------
def hit_to_result(hit: dict[str, Any]) -> dict[str, Any]:
    source = hit.get("_source", {})
    highlight = hit.get("highlight", {})

    title = source.get("title", "Untitled document")
    url = source.get("url", "#")
    snippet = source.get("snippet", "")

    if highlight.get("title"):
        title = highlight["title"][0]

    if highlight.get("snippet"):
        snippet = highlight["snippet"][0]
    elif highlight.get("body"):
        snippet = highlight["body"][0]
    elif not snippet:
        snippet = (source.get("body") or "")[:180]

    return {
        "id": hit.get("_id"),
        "title": title,
        "url": url,
        "snippet": snippet,
        "score": hit.get("_score", 0),
    }


def run_search(query_body: dict[str, Any]) -> list[dict[str, Any]]:
    response = client.search(
        index=OPENSEARCH_INDEX,
        body=query_body,
    )
    hits = response.get("hits", {}).get("hits", [])
    return [hit_to_result(hit) for hit in hits]


# -----------------------------
# Routes
# -----------------------------
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "demo_terms": DEMO_TERMS,
            "has_searched": False,
            "results": [],
            "fallback_results": [],
            "submitted_query": "",
        },
    )


@app.get("/suggest")
async def suggest(
    q: str = Query("", min_length=0, max_length=200),
    limit: int = Query(5, ge=1, le=10),
):
    if not q.strip():
        return JSONResponse({"query": q, "count": 0, "suggestions": []})

    results = run_search(build_suggest_query(q, size=limit))
    return JSONResponse(
        {
            "query": q,
            "count": len(results),
            "suggestions": results,
        }
    )


@app.get("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    q: str = Query(..., min_length=1, max_length=200),
):
    submitted_query = q.strip()
    results = run_search(build_search_query(submitted_query, size=10))

    fallback_results = []
    if not results:
        fallback_results = run_search(build_fallback_query(submitted_query, size=3))

    context = {
        "request": request,
        "submitted_query": submitted_query,
        "results": results,
        "fallback_results": fallback_results,
        "has_searched": True,
    }

    is_htmx = request.headers.get("HX-Request") == "true"
    if is_htmx:
        return templates.TemplateResponse("partials/search_results.html", context)

    return templates.TemplateResponse("index.html", context)