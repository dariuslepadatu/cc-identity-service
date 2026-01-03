from flask import Flask
from init.config import Config
from init.instances import cors
from init.tracing import setup_tracing


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    cors.init_app(app)

    from ops_id.id_api import ops_id
    app.register_blueprint(ops_id)
    # setup_tracing(app)
    return app
