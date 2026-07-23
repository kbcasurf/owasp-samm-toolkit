from samm_tool.webapp import db


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get("/assessments/new")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_valid_submission_creates_assessment_and_redirects_to_first_question(
    app, logged_in_client
):
    response = logged_in_client.post(
        "/assessments/new",
        data={
            "csrf_token": "x",
            "organization": "TargetOrg",
            "project": "ProjX",
            "interviewee": "Bob",
            "assessment_date": "2026-07-22",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/questionnaire?step=0")

    conn = db.get_connection(app.config["DATABASE"])
    with conn:
        row = conn.execute(
            "SELECT * FROM assessments WHERE organization = ?", ("TargetOrg",)
        ).fetchone()
    conn.close()
    assert row["project"] == "ProjX"
    assert row["status"] == "in_progress"


def test_missing_field_reredners_form_without_creating_assessment(app, logged_in_client):
    response = logged_in_client.post(
        "/assessments/new",
        data={"csrf_token": "x", "organization": "", "project": "ProjX",
              "interviewee": "Bob", "assessment_date": "2026-07-22"},
    )
    assert response.status_code == 200
    conn = db.get_connection(app.config["DATABASE"])
    count = conn.execute("SELECT COUNT(*) AS n FROM assessments").fetchone()["n"]
    conn.close()
    assert count == 0
