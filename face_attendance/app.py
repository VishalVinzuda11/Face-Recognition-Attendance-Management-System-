"""
app.py — Flask application factory and entry point
"""
import os
from flask import Flask, render_template
from flask_login import LoginManager
from flask_mail import Mail
from config import get_config
from models.database import init_db
from routes import register_blueprints

# Flask-Mail instance (used by email_utils)
mail = Mail()


def create_app(config_class=None):
    """Application factory pattern — enables easy testing."""
    app = Flask(__name__)

    # Load config
    cfg = config_class or get_config()
    app.config.from_object(cfg)

    # Ensure upload folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join("static", "uploads", "photos"), exist_ok=True)

    # Init extensions
    mail.init_app(app)
    _init_login_manager(app)

    # Init database (creates tables + seeds admin)
    init_db(app)

    # Register all blueprints
    register_blueprints(app)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app


def _init_login_manager(app):
    lm = LoginManager()
    lm.init_app(app)
    lm.login_view       = "auth.login"
    lm.login_message    = "Please log in to access this page."
    lm.login_message_category = "warning"

    @lm.user_loader
    def load_user(user_id):
        from models.user import User
        return User.query.get(int(user_id))


# ── Run directly (development)
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
