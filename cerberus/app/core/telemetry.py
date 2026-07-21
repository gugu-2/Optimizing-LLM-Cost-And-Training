"""
Cerberus Enterprise Observability (Phase 1)
OpenTelemetry bindings for exporting distributed traces to Prometheus/Grafana and Jaeger.
Falls back to a no-op stub if the optional 'opentelemetry-*' packages are not installed.
"""

import logging

logger = logging.getLogger("cerberus.telemetry")

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    _OTEL_AVAILABLE = True
except ImportError:
    _OTEL_AVAILABLE = False
    logger.info(
        "[TELEMETRY] opentelemetry packages not installed. "
        "Install with: pip install opentelemetry-api opentelemetry-sdk "
        "opentelemetry-exporter-otlp opentelemetry-instrumentation-fastapi"
    )


class TelemetryManager:
    def __init__(self):
        self.provider = None
        self.tracer = None

    def setup(self, app, service_name="cerberus-sidecar", endpoint="http://localhost:4317"):
        """
        Initializes OpenTelemetry for the FastAPI app.
        In a real deployment, this pushes traces to an OTEL collector.
        If the opentelemetry packages are not installed, this is a no-op.
        """
        if not _OTEL_AVAILABLE:
            logger.warning("[TELEMETRY] Skipping setup — opentelemetry packages not installed.")
            return
        try:
            self.provider = TracerProvider()
            processor = BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint))
            self.provider.add_span_processor(processor)
            trace.set_tracer_provider(self.provider)
            self.tracer = trace.get_tracer(service_name)

            FastAPIInstrumentor.instrument_app(app)
            logger.info(f"[TELEMETRY] OpenTelemetry initialized. Exporting traces to {endpoint}")
        except Exception as e:
            logger.warning(f"[TELEMETRY] Could not initialize OpenTelemetry (likely no collector running): {e}")


telemetry_manager = TelemetryManager()
