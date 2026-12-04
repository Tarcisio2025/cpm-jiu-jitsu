from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "chave-desenvolvimento-cpm-jiujitsu"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///cpm_jiujitsu.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    with app.app_context():
        from app import models  # noqa: F401
        from app.routes import main_bp
        app.register_blueprint(main_bp)
        db.create_all()

    return app
