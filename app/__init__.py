from flask import Flask, render_template
from sqlalchemy.exc import IntegrityError

from .extensions import db, login_manager
from .models import User


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "change-this-in-production"
    app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://admin:admin@localhost/star_admin_flask"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .auth import auth_bp
    from .main import main_bp
    from .people import people_bp
    from .users import users_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(people_bp)

    @app.errorhandler(401)
    def unauthorized(_):
        return render_template("errors/401.html"), 401

    @app.errorhandler(404)
    def not_found(_):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_):
        return render_template("errors/500.html"), 500

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(_):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.teardown_request
    def teardown_request(_exc):
        if _exc is not None:
            db.session.rollback()

    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username="admin").first():
            User.create_admin_default()

    return app
