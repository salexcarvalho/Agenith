"""OTel instrumentation produces spans consumable by an OTLP receiver (feature 021, FR-004)."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


class TestOtelInstrumentation:
    def test_a_request_produces_a_span_capturable_by_an_exporter(self):
        """Mirrors what a real OTLP receiver would see — an in-memory exporter stands in for the
        Collector here, proving the instrumentation itself (not the optional profile) is what
        produces spans (FR-004)."""
        exporter = InMemorySpanExporter()
        provider = TracerProvider(resource=Resource.create({SERVICE_NAME: "test-otel-instrumentation"}))
        provider.add_span_processor(SimpleSpanProcessor(exporter))

        app = FastAPI()

        @app.get("/traced")
        def traced():
            return {"ok": True}

        FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
        try:
            client = TestClient(app, base_url="https://testserver")
            resp = client.get("/traced")
            assert resp.status_code == 200

            spans = exporter.get_finished_spans()
            assert len(spans) >= 1
            assert any(s.name.endswith("/traced") or "traced" in s.name for s in spans)
        finally:
            FastAPIInstrumentor.uninstrument_app(app)

    def test_custom_span_attributes_are_capturable(self):
        exporter = InMemorySpanExporter()
        provider = TracerProvider(resource=Resource.create({SERVICE_NAME: "test-span-attrs"}))
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        tracer = trace.get_tracer("test", tracer_provider=provider)

        with tracer.start_as_current_span("manual-span") as span:
            span.set_attribute("run_id", "run-123")

        spans = exporter.get_finished_spans()
        assert spans[-1].attributes["run_id"] == "run-123"
