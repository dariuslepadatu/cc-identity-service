import time
from flask import Flask, request
from init.config import Config
from init.instances import cors
from init.tracing import setup_tracing
from init.metrics import HTTP_REQUESTS_TOTAL, HTTP_REQUEST_DURATION_SECONDS

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    cors.init_app(app)

    from ops_id.id_api import ops_id
    app.register_blueprint(ops_id)

    from ops_id.metrics_api import metrics_bp
    app.register_blueprint(metrics_bp)

    setup_tracing(app)

    @app.before_request
    def _start_timer():
        request._start_time = time.perf_counter()

    @app.after_request
    def _record_metrics(response):
        try:
            rule = getattr(request, "url_rule", None)
            path = rule.rule if rule else request.path
            method = request.method
            status = str(response.status_code)

            HTTP_REQUESTS_TOTAL.labels(method=method, path=path, status=status).inc()

            start = getattr(request, "_start_time", None)
            if start is not None:
                HTTP_REQUEST_DURATION_SECONDS.labels(method=method, path=path).observe(
                    time.perf_counter() - start
                )
        except Exception:
            pass
        return response

    return app
