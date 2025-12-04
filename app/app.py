from flask import Flask, request
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
import logging

# ------------------ Logging ------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sample-app")

# ------------------ Tracing ------------------
trace.set_tracer_provider(
    TracerProvider(resource=Resource.create({"service.name": "sample-app"}))
)
tracer = trace.get_tracer(__name__)

jaeger_exporter = JaegerExporter(
    agent_host_name="jaeger",  # matches Docker Compose service name
    agent_port=6831,
)
span_processor = BatchSpanProcessor(jaeger_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# ------------------ Prometheus ------------------
REQUEST_COUNTER = Counter("http_requests_total", "Total HTTP Requests", ["method", "endpoint"])

# ------------------ Flask App ------------------
app = Flask(__name__)

@app.route("/")
def home():
    REQUEST_COUNTER.labels(method="GET", endpoint="/").inc()
    with tracer.start_as_current_span("home-endpoint"):
        logger.info("Home endpoint was called")
        return "Hello from Sample App!"

@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

@app.route("/hello/<name>")
def hello(name):
    REQUEST_COUNTER.labels(method="GET", endpoint="/hello").inc()
    with tracer.start_as_current_span("hello-endpoint"):
        logger.info(f"Hello endpoint called with name={name}")
        return f"Hello, {name}!"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

