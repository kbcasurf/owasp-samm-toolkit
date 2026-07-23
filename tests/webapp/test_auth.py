from samm_tool.webapp import create_app
from samm_tool.webapp.auth import login_required


def test_register_creates_user_and_logs_in(client, register):
    response = register()
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    with client.session_transaction() as sess:
        assert sess["user_id"] is not None


def test_register_rejects_short_password(client, register):
    response = register(password="short")
    assert response.status_code == 200  # re-renders the form with an error
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_register_rejects_duplicate_email(client, register):
    register(email="dup@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = register(email="dup@example.com", name="Outra Ana")
    assert response.status_code == 200
    assert "cadastrado".encode("utf-8") in response.data


def test_login_success_redirects_to_dashboard(client, register):
    register(email="login@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login", data={"email": "login@example.com", "password": "correcthorse"}
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    with client.session_transaction() as sess:
        assert sess["user_id"] is not None


def test_login_wrong_password_fails(client, register):
    register(email="wrong@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login", data={"email": "wrong@example.com", "password": "nope"}
    )
    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_logout_clears_session(logged_in_client):
    response = logged_in_client.post("/logout")
    assert response.status_code == 302
    with logged_in_client.session_transaction() as sess:
        assert "user_id" not in sess


def test_login_required_redirects_anonymous_user():
    from flask import Flask

    probe = Flask(__name__)
    probe.secret_key = "test"

    @probe.route("/protected")
    @login_required
    def protected():
        return "secret"

    response = probe.test_client().get("/protected")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_csrf_is_enforced_outside_testing_mode(tmp_path):
    app = create_app(
        db_path=str(tmp_path / "csrf.db"), testing=False, instance_path=str(tmp_path)
    )
    response = app.test_client().post(
        "/register",
        data={
            "name": "Ana",
            "role": "Analyst",
            "organization": "Acme",
            "email": "csrf@example.com",
            "password": "correcthorse",
            # no csrf_token field
        },
    )
    assert response.status_code == 400


def test_logout_csrf_is_enforced_outside_testing_mode(tmp_path):
    app = create_app(
        db_path=str(tmp_path / "csrf.db"), testing=False, instance_path=str(tmp_path)
    )
    response = app.test_client().post("/logout")  # no csrf_token field
    assert response.status_code == 400


def test_login_rejects_offsite_next_redirect(client, register):
    register(email="offsite@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=https://evil.example/x",
        data={"email": "offsite@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_login_rejects_protocol_relative_next_redirect(client, register):
    register(email="protorel@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=//evil.example",
        data={"email": "protorel@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_login_rejects_backslash_next_redirect(client, register):
    # Some browsers normalize a leading "\" like "/", so "/\evil.example" can be
    # interpreted as "//evil.example" (protocol-relative) even though it passes
    # a naive `startswith("/") and not startswith("//")` check.
    register(email="backslash@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=/\\evil.example",
        data={"email": "backslash@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_login_rejects_multi_slash_next_redirect(client, register):
    # `urlsplit()` only recognizes exactly `//host/...` as carrying a network
    # location; with three or more leading slashes it dumps everything into
    # `path` and reports an empty `netloc`. Browsers (Chrome in particular)
    # still treat this as protocol-relative/absolute, so it must be rejected
    # even though a naive urlsplit-only check would wave it through.
    register(email="multislash@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=////evil.example",
        data={"email": "multislash@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_login_rejects_triple_slash_next_redirect(client, register):
    register(email="tripleslash@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=///evil.example",
        data={"email": "tripleslash@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_login_honors_legitimate_relative_next_redirect(client, register):
    register(email="relnext@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=/assessments/new",
        data={"email": "relnext@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/assessments/new"


def test_login_honors_other_legitimate_relative_next_redirect(client, register):
    # Confirm the allowlist isn't over-tightened: a deeper multi-segment path
    # with a query string is still accepted.
    register(email="deepnext@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=/assessments/42/questions",
        data={"email": "deepnext@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/assessments/42/questions"


def test_login_rejects_encoded_tab_next_redirect(client, register):
    # `/%09///evil.example` decodes to a literal tab before the slashes. The
    # old "leading run of slashes" regex only saw one leading slash (the tab
    # isn't `/` or `\`), but Werkzeug strips the tab internally, so the
    # effective Location became `//evil.example` -- an off-site redirect. The
    # allowlist rejects any control character outright.
    register(email="tabnext@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login?next=/%09///evil.example",
        data={"email": "tabnext@example.com", "password": "correcthorse"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def _crlf_next_response(tmp_path, email, next_value):
    # Drive a real (testing=False) app so exceptions surface as a 500 response
    # instead of propagating, the way the CSRF-outside-testing tests do. CSRF
    # is enforced here, so we seed a token in the session and echo it back.
    app = create_app(
        db_path=str(tmp_path / "crlf.db"), testing=False, instance_path=str(tmp_path)
    )
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["csrf_token"] = "tok"
    client.post(
        "/register",
        data={
            "name": "Ana",
            "role": "Analyst",
            "organization": "Acme",
            "email": email,
            "password": "correcthorse",
            "csrf_token": "tok",
        },
    )
    with client.session_transaction() as sess:
        sess.clear()
        sess["csrf_token"] = "tok"
    return client.post(
        f"/login?next={next_value}",
        data={"email": email, "password": "correcthorse", "csrf_token": "tok"},
    )


def test_login_rejects_encoded_newline_next_redirect(tmp_path):
    # `/%0a///evil.example` decodes to an embedded newline. Werkzeug's own
    # CRLF header-injection guard would raise `ValueError` -> uncaught 500 if
    # this reached `redirect()`. The allowlist refuses control characters
    # before parsing, so the response must be a clean 302 to `/`, not a 500.
    response = _crlf_next_response(tmp_path, "nl@example.com", "/%0a///evil.example")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_login_rejects_encoded_carriage_return_next_redirect(tmp_path):
    response = _crlf_next_response(tmp_path, "cr@example.com", "/%0d///evil.example")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
