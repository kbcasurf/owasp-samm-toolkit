"""Registration, login, logout, CSRF, and the login_required decorator."""

import functools
import re
import secrets
import sqlite3
from urllib.parse import urlencode, urlsplit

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


# A safe `next` target is a same-origin relative path: exactly one leading
# `/` that is NOT followed by another `/`, then anything else (or the bare
# root `/`). This is a positive allowlist, not a pattern to blacklist -- see
# `_is_safe_redirect_target`'s docstring for why that distinction matters.
_SAFE_RELATIVE_PATH_RE = re.compile(r"^/([^/].*)?$", re.DOTALL)


def _is_safe_redirect_target(candidate, host):
    """Return True only if `candidate` is a safe same-origin relative path.

    This validates by POSITIVE ALLOWLIST rather than by trying to enumerate
    (and denylist) every string that a browser might interpret as off-site.
    That earlier denylist approach was bypassed twice: once by three-or-more
    leading slashes (`///evil.example`, which `urlsplit` mis-parses as a
    path), and once by a percent-encoded control character before the slashes
    (`/%09///evil.example`, whose decoded tab defeated the "leading run of
    slashes" regex while Werkzeug stripped the tab internally, yielding an
    effective `//evil.example`). Rather than keep patching, we now accept a
    value ONLY when EVERY one of these holds:

    1. No ASCII control characters at all: no character with ordinal < 0x20
       (tab, CR, LF, and everything else in that range) and not 0x7F (DEL).
       This is checked on the RAW string, before any parsing or
       normalization, so it does not matter what `urlsplit`/Werkzeug/
       `iri_to_uri` would later "helpfully" strip -- we simply refuse the
       input outright. (It also closes the sibling bug where an encoded
       newline reached `redirect()` and raised an uncaught `ValueError` ->
       500: such a value never gets past this check.)
    2. No backslash (`\\`) anywhere. Some browsers treat `\\` like `/`, so a
       backslash could smuggle in a second leading separator.
    3. It matches `^/[^/]` -- a single leading `/` immediately followed by a
       non-`/` character -- or is the bare root `/`. This is what actually
       enforces "one leading slash, no more": `//x`, `///x`, `////x`, the
       empty string, and any scheme-relative or scheme-carrying value
       (`evil.example`, `https://evil.example`) all fail here.
    4. Belt-and-suspenders: the value is also run through `urlsplit()` and
       rejected unless both `scheme` and `netloc` are empty. Steps 1-3 are
       what make this safe; step 4 only adds defense in depth.

    Why this is sound and cannot be re-broken by encoding tricks: by the time
    this function runs, `request.args.get()` has already percent-decoded the
    value, so `%2F` is a literal `/` counted like any other slash and `%09`
    is a literal tab caught by step 1. There is no way to smuggle a network
    location (netloc) into a string that both starts with `/` followed by a
    non-`/` character AND contains no backslash AND contains no control
    characters -- a netloc requires either `//`, a `\\`-that-browsers-read-
    as-`/`, or a scheme separator, none of which can appear in the accepted
    shape. Unicode homoglyphs are irrelevant: they are ordinary path
    characters here, never separators. PLEASE keep this an allowlist -- do
    not "fix" a future report by adding another denylist rule.
    """
    if not candidate:
        return False
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in candidate):
        return False
    if "\\" in candidate:
        return False
    if not _SAFE_RELATIVE_PATH_RE.match(candidate):
        return False
    parts = urlsplit(candidate)
    if parts.scheme or parts.netloc:
        return False
    return True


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
            if (
                not next_url
                or not next_url.startswith("/")
                or not _is_safe_redirect_target(next_url, request.host)
            ):
                next_url = "/"
            return redirect(next_url)

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    if not validate_csrf(request.form.get("csrf_token")):
        return "Invalid CSRF token", 400
    session.clear()
    return redirect(url_for("auth.login"))
