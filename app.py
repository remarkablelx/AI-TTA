import os

from flask import Flask
from flask_cors import CORS
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import BadRequest, NotFound

from config.db_config import ROOT, database_uri, db_init
from routes.admin import admin
from routes.record import record
from routes.report import report
from routes.result import result
from routes.user import user
from routes.video import video


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(PROJECT_ROOT=ROOT, SQLALCHEMY_TRACK_MODIFICATIONS=False)
    app.config.update(test_config or {})
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        app.config["SQLALCHEMY_DATABASE_URI"] = database_uri()
    db_init.init_app(app)
    CORS(app)
    for blueprint in (user, video, record, admin, result, report):
        app.register_blueprint(blueprint, url_prefix="/" + blueprint.name)

    @app.errorhandler(BadRequest)
    @app.errorhandler(NotFound)
    def invalid_request(error):
        return {"code": "-1", "message": error.description}, error.code

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db_init.session.rollback()
        return {"code": "-1", "message": "数据库操作失败"}, 503

    @app.get("/")
    def ping():
        return "ok"

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        host=os.getenv("FLASK_HOST", "0.0.0.0"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() in {"1", "true", "yes", "on"},
    )
