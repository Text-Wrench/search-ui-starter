from typing import List
from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

app = FastAPI(title="Document Search Demo")
templates = Jinja2Templates(directory="templates")


class Document(BaseModel):
    id: int
    title: str
    url: str
    snippet: str
    keywords: List[str]


MOCK_DOCUMENTS: List[Document] = [
    Document(
        id=1,
        title="Employee Onboarding Guide Test",
        url="https://docs.example.com/hr/employee-onboarding-guide",
        snippet="Overview of first-week setup, benefits enrollment, equipment requests, and required training for new hires.",
        keywords=["employee", "onboarding", "guide", "training", "new hire", "hr"],
    ),
    Document(
        id=2,
        title="API Authentication Standards",
        url="https://docs.example.com/engineering/api-authentication-standards",
        snippet="Authentication patterns for internal and external APIs including OAuth, token rotation, and service account guidance.",
        keywords=["api", "authentication", "oauth", "token", "security", "engineering"],
    ),
    Document(
        id=3,
        title="Quarterly Product Roadmap",
        url="https://docs.example.com/product/quarterly-product-roadmap",
        snippet="Upcoming product priorities, release milestones, dependencies, and ownership across teams.",
        keywords=["quarterly", "product", "roadmap", "planning", "milestones"],
    ),
    Document(
        id=4,
        title="Incident Response Runbook",
        url="https://docs.example.com/security/incident-response-runbook",
        snippet="Standard operating procedure for triage, communication, escalation, and post-incident review.",
        keywords=["incident", "response", "runbook", "security", "triage", "escalation"],
    ),
    Document(
        id=5,
        title="Design System Foundations",
        url="https://docs.example.com/design/design-system-foundations",
        snippet="Core design tokens, component usage patterns, accessibility guidance, and layout conventions.",
        keywords=["design", "system", "components", "accessibility", "ui", "tokens"],
    ),
    Document(
        id=6,
        title="Remote Work Policy",
        url="https://docs.example.com/people/remote-work-policy",
        snippet="Expectations for remote work, communication norms, equipment support, and scheduling flexibility.",
        keywords=["remote", "work", "policy", "people", "equipment"],
    ),
    Document(
        id=7,
        title="Customer Support Escalation Matrix",
        url="https://docs.example.com/support/customer-support-escalation-matrix",
        snippet="Escalation paths by issue severity, ownership, SLA expectations, and communication templates.",
        keywords=["support", "escalation", "customer", "sla", "severity"],
    ),
    Document(
        id=8,
        title="Engineering Architecture Decision Log",
        url="https://docs.example.com/engineering/architecture-decision-log",
        snippet="Historical architecture decisions, tradeoffs considered, and approved implementation directions.",
        keywords=["engineering", "architecture", "decision", "log", "technical"],
    ),
]


def rank_documents(query: str) -> List[dict]:
    q = query.strip().lower()
    if not q:
        return []

    ranked = []
    for doc in MOCK_DOCUMENTS:
        score = 0

        title = doc.title.lower()
        snippet = doc.snippet.lower()
        keywords = [kw.lower() for kw in doc.keywords]

        if q in title:
            score += 8
        if q in snippet:
            score += 3

        for kw in keywords:
            if kw in q or q in kw:
                score += 4

        for token in q.split():
            if token in title:
                score += 2
            if token in snippet:
                score += 1
            if any(token in kw for kw in keywords):
                score += 2

        if score > 0:
            ranked.append(
                {
                    "id": doc.id,
                    "title": doc.title,
                    "url": doc.url,
                    "snippet": doc.snippet,
                    "keywords": doc.keywords,
                    "score": score,
                }
            )

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked


def get_fallback_results(query: str) -> List[dict]:
    q = query.strip().lower()

    soft_matches = []
    for doc in MOCK_DOCUMENTS:
        score = 0
        title = doc.title.lower()
        snippet = doc.snippet.lower()
        keywords = [kw.lower() for kw in doc.keywords]

        for token in q.split():
            if not token:
                continue
            if token in title:
                score += 1
            if token in snippet:
                score += 1
            if any(kw.startswith(token[:1]) for kw in keywords if token):
                score += 1

        soft_matches.append(
            {
                "id": doc.id,
                "title": doc.title,
                "url": doc.url,
                "snippet": doc.snippet,
                "keywords": doc.keywords,
                "score": score,
            }
        )

    soft_matches.sort(key=lambda x: x["score"], reverse=True)
    top = soft_matches[:3]
    return top if top else [doc.model_dump() for doc in MOCK_DOCUMENTS[:3]]


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "demo_terms": [
                "onboarding guide",
                "api authentication",
                "quarterly roadmap",
                "incident response",
                "design system",
            ],
        },
    )


@app.get("/suggest")
async def suggest(
    q: str = Query("", min_length=0, max_length=200),
    limit: int = Query(5, ge=1, le=10),
):
    matches = rank_documents(q)[:limit] if q.strip() else []
    return JSONResponse(
        {
            "query": q,
            "count": len(matches),
            "suggestions": matches,
        }
    )


@app.get("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    q: str = Query(..., min_length=1, max_length=200),
):
    matches = rank_documents(q)
    fallback_results = [] if matches else get_fallback_results(q)

    # HTMX requests usually send HX-Request: true
    is_htmx = request.headers.get("HX-Request") == "true"

    context = {
        "request": request,
        "submitted_query": q,
        "results": matches,
        "fallback_results": fallback_results,
        "has_searched": True,
    }

    if is_htmx:
        return templates.TemplateResponse("partials/search_results.html", context)

    # Non-HTMX direct browser hit
    return templates.TemplateResponse("index.html", context)