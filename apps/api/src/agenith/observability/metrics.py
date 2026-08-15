"""Prometheus metrics endpoint (feature 021, FR-003, research.md Decision 2).

Always mounted, regardless of `observability` Compose profile state — the endpoint's existence and
function never depend on anything actually scraping it (User Story 1 scenario 3).
"""
from __future__ import annotations

import time

from fastapi import APIRouter, FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware

REQUEST_COUNT = Counter(
    "agenith_http_requests_total",
    "Total HTTP requests",
    labelnames=("method", "route", "status_class"),
)
REQUEST_LATENCY = Histogram(
    "agenith_http_request_duration_seconds",
    "HTTP request latency in seconds",
    labelnames=("method", "route"),
)

router = APIRouter(tags=["observability"])


@router.get("/metrics")
def metrics_route() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Never label metrics with raw path params (an ID) — FR-009's "no unnecessary content"
        # extends to metrics labels too (data-model.md MetricsEndpoint.labels note): the route
        # TEMPLATE (e.g. "/ideas/{idea_id}"), not the resolved path, is the only safe label value.
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start

        route = request.scope.get("route")
        route_template = getattr(route, "path", request.url.path)
        status_class = f"{response.status_code // 100}xx"

        REQUEST_COUNT.labels(method=request.method, route=route_template, status_class=status_class).inc()
        REQUEST_LATENCY.labels(method=request.method, route=route_template).observe(duration)
        return response


def mount_metrics(app: FastAPI) -> None:
    app.add_middleware(MetricsMiddleware)
    app.include_router(router)
