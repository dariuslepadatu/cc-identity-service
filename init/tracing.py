from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from init.config import Config

def setup_tracing(app):
    endpoint = getattr(Config, "JAEGER_EXPORTER_URL", None)

    if not endpoint:
        app.logger.info("Tracing disabled (JAEGER_EXPORTER_URL not set).")
        return

    resource = Resource(attributes={"service.name": "CC-Identity-Service"})
    tracer_provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(tracer_provider)

    span_exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
    tracer_provider.add_span_processor(BatchSpanProcessor(span_exporter))

    FlaskInstrumentor().instrument_app(app)
    RequestsInstrumentor().instrument()

    app.logger.info(f"Tracing enabled with OTLP exporter to {endpoint}")
