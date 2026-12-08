import os
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "main.login"
login_manager.login_message = "Por favor, faça login para acessar o painel."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    from app.models import Usuario

    return db.session.get(Usuario, int(user_id))


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "chave-desenvolvimento-cpm-jiujitsu"
    )
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///cpm_jiujitsu.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        from app.models import Usuario
        from app.routes import main_bp

        app.register_blueprint(main_bp)
        db.create_all()

        if not app.config.get("TESTING"):
            admin_existente = Usuario.query.filter_by(perfil="admin").first()
            if not admin_existente:
                admin = Usuario(
                    nome="Prof. Tarcísio",
                    email="admin@cpmjiujitsu.com",
                    perfil="admin",
                    ativo=True,
                )
                admin.definir_senha("cpm2026")
                db.session.add(admin)
                db.session.commit()

    return app
