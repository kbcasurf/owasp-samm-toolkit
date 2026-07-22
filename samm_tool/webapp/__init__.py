"""Local Flask web app: login, interview, and results for OWASP SAMM assessments."""

import os

from flask import Flask

from . import auth, db, interview


def _load_or_create_secret_key(instance_path):
    key_path = os.path.join(instance_path, "secret_key")
    if os.path.exists(key_path):
        with open(key_path, encoding="utf-8") as fh:
            return fh.read().strip()
    key = os.urandom(32).hex()
    with open(key_path, "w", encoding="utf-8") as fh:
        fh.write(key)
    os.chmod(key_path, 0o600)
    return key


def create_app(db_path=None, testing=False, instance_path=None):
    app = Flask(__name__, instance_relative_config=True, instance_path=instance_path)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config["DATABASE"] = db_path or os.path.join(app.instance_path, "samm.db")
    app.config["TESTING"] = testing
    app.config["CSRF_ENABLED"] = not testing
    app.secret_key = (
        "test-secret-key" if testing else _load_or_create_secret_key(app.instance_path)
    )

    db.init_db(app.config["DATABASE"])

    app.jinja_env.globals["csrf_token"] = auth.generate_csrf_token

    app.register_blueprint(auth.bp)
    app.register_blueprint(interview.bp)

    return app
