"""Registration, login, logout, CSRF, and the login_required decorator."""

import functools
import secrets
import sqlite3
from urllib.parse import urlencode

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from . import db as webapp_db

bp = Blueprint("auth", __name__)

MIN_PASSWORD_LENGTH = 8


def hash_password(password):
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)


def generate_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf(token):
    if not current_app.config.get("CSRF_ENABLED", True):
        return True
    expected = session.get("csrf_token")
    return bool(expected) and bool(token) and secrets.compare_digest(expected, token)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            # Hardcoded path (not url_for) so this works even when the auth
            # blueprint isn't registered on the current app.
            return redirect("/login?" + urlencode({"next": request.path}))
        return view(*args, **kwargs)
    return wrapped


def _conn():
    return webapp_db.get_connection(current_app.config["DATABASE"])


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token")):
            return "Invalid CSRF token", 400

        name = request.form.get("name", "").strip()
        role = request.form.get("role", "").strip()
        organization = request.form.get("organization", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        error = None
        if not all([name, role, organization, email, password]):
            error = "Preencha todos os campos."
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = f"A senha deve ter ao menos {MIN_PASSWORD_LENGTH} caracteres."

        if error is None:
            conn = _conn()
            try:
                user_id = webapp_db.create_user(
                    conn, name, role, organization, email, hash_password(password)
                )
            except sqlite3.IntegrityError:
                error = f"O e-mail {email} já está cadastrado."
            else:
                session.clear()
                session["user_id"] = user_id
                return redirect("/")
            finally:
                conn.close()

        flash(error)

    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token")):
            return "Invalid CSRF token", 400

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = _conn()
        try:
            user = webapp_db.get_user_by_email(conn, email)
        finally:
            conn.close()

        if user is None or not verify_password(user["password_hash"], password):
            flash("E-mail ou senha inválidos.")
        else:
            session.clear()
            session["user_id"] = user["id"]
            next_url = request.args.get("next")
            if not next_url or not next_url.startswith("/") or next_url.startswith("//"):
                next_url = "/"
            return redirect(next_url)

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    if not validate_csrf(request.form.get("csrf_token")):
        return "Invalid CSRF token", 400
    session.clear()
    return redirect(url_for("auth.login"))
