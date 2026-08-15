"""OpenTelemetry SDK configuration (feature 021, FR-004/FR-006/FR-011, research.md Decision 1).

Instrumentation itself is CORE — it always runs, producing spans/metrics internally — regardless
of whether the optional `observability` Compose profile (OTel Collector/Prometheus/Grafana) is
enabled. Only the OTLP *export* is conditional on `OTEL_EXPORTER_ENDPOINT` being set, and even then
`BatchSpanProcessor`'s background-thread export means an unreachable Collector never blocks a
request (FR-011) — it just fails to export, silently, exactly like 017/020's other best-effort
external calls.
"""
from __future__ import annotations

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from agenith.config import Settings
from agenith.observability.redaction import RedactingSpanProcessor


def configure_otel(app: FastAPI, settings: Settings, service_name: str = "agenith-api") -> None:
    resource = Resource.create({SERVICE_NAME: service_name})
    provider = TracerProvider(resource=resource)

    if settings.OTEL_EXPORTER_ENDPOINT:
        exporter = OTLPSpanExporter(endpoint=settings.OTEL_EXPORTER_ENDPOINT, insecure=True)
        # feature 021 FR-009/T038: redact span attributes before they reach the real exporter.
        provider.add_span_processor(RedactingSpanProcessor(BatchSpanProcessor(exporter)))

    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)


def configure_otel_worker(settings: Settings, service_name: str = "agenith-worker") -> None:
    """Same TracerProvider/exporter setup as `configure_otel`, minus FastAPI instrumentation —
    the worker process has no ASGI app to instrument (FR-004's "API and worker" both instrumented,
    each in the shape appropriate to what they actually are)."""
    resource = Resource.create({SERVICE_NAME: service_name})
    provider = TracerProvider(resource=resource)

    if settings.OTEL_EXPORTER_ENDPOINT:
        exporter = OTLPSpanExporter(endpoint=settings.OTEL_EXPORTER_ENDPOINT, insecure=True)
        provider.add_span_processor(RedactingSpanProcessor(BatchSpanProcessor(exporter)))

    trace.set_tracer_provider(provider)


def get_tracer(name: str = "agenith"):
    return trace.get_tracer(name)
