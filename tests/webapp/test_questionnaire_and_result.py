from samm_tool.webapp import db


def _new_assessment(app, user_email="ana@example.com"):
    conn = db.get_connection(app.config["DATABASE"])
    user = db.get_user_by_email(conn, user_email)
    aid = db.create_assessment(conn, user["id"], "TargetOrg", "ProjX", "Bob", "2026-07-22")
    conn.close()
    return aid


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get("/assessments/1/questionnaire")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_questionnaire_shows_first_question_by_default(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.get(f"/assessments/{aid}/questionnaire")
    assert response.status_code == 200
    assert b"SM" in response.data
    assert "Pergunta 1 de 30".encode("utf-8") in response.data


def test_answering_advances_to_next_step(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.post(
        f"/assessments/{aid}/questionnaire",
        data={
            "csrf_token": "ignored-in-testing-mode",
            "step": "0",
            "level_1": "1.0",
            "level_2": "0.5",
            "level_3": "0.0",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith(
        f"/assessments/{aid}/questionnaire?step=1"
    )
    conn = db.get_connection(app.config["DATABASE"])
    assert db.get_answers_for_stream(conn, aid, "SM", "A") == {1: 1.0, 2: 0.5, 3: 0.0}
    conn.close()


def test_invalid_answer_value_is_rejected_without_saving(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.post(
        f"/assessments/{aid}/questionnaire",
        data={"csrf_token": "x", "step": "0", "level_1": "0.9", "level_2": "0.0", "level_3": "0.0"},
    )
    assert response.status_code == 200
    conn = db.get_connection(app.config["DATABASE"])
    assert db.get_answers_for_stream(conn, aid, "SM", "A") == {}
    conn.close()


def test_other_users_assessment_is_not_accessible(app, client, register):
    register(email="owner@example.com")
    aid = _new_assessment(app, user_email="owner@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    register(email="intruder@example.com")
    response = client.get(f"/assessments/{aid}/questionnaire")
    assert response.status_code == 404


def _answer_all_steps(client, app, aid):
    for step, (code, stream) in enumerate(db.QUESTION_SEQUENCE):
        response = client.post(
            f"/assessments/{aid}/questionnaire",
            data={
                "csrf_token": "x", "step": str(step),
                "level_1": "1.0", "level_2": "1.0", "level_3": "1.0",
            },
        )
    return response


def test_completing_last_step_marks_completed_and_redirects_to_result(app, logged_in_client):
    aid = _new_assessment(app)
    response = _answer_all_steps(logged_in_client, app, aid)
    assert response.status_code == 302
    assert response.headers["Location"].endswith(f"/assessments/{aid}/result")
    conn = db.get_connection(app.config["DATABASE"])
    assert db.get_assessment(conn, aid)["status"] == "completed"
    conn.close()


def test_result_redirects_back_to_questionnaire_when_incomplete(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.get(f"/assessments/{aid}/result")
    assert response.status_code == 302
    assert "questionnaire" in response.headers["Location"]


def test_result_shows_scores_and_escapes_user_input(app, logged_in_client):
    aid = _new_assessment(app)
    _answer_all_steps(logged_in_client, app, aid)
    conn = db.get_connection(app.config["DATABASE"])
    conn.execute(
        "UPDATE assessments SET organization = ? WHERE id = ?",
        ("<script>alert(1)</script>", aid),
    )
    conn.commit()
    conn.close()

    response = logged_in_client.get(f"/assessments/{aid}/result")
    assert response.status_code == 200
    assert b"3.00" in response.data  # every level answered 1.0 -> overall score 3.00
    assert b"<script>alert(1)</script>" not in response.data
    assert b"&lt;script&gt;" in response.data


def test_downloadable_report_and_radar_are_generated(app, logged_in_client):
    aid = _new_assessment(app)
    _answer_all_steps(logged_in_client, app, aid)
    logged_in_client.get(f"/assessments/{aid}/result")

    report_response = logged_in_client.get(f"/assessments/{aid}/download/report.md")
    assert report_response.status_code == 200
    assert b"OWASP SAMM" in report_response.data

    radar_response = logged_in_client.get(f"/assessments/{aid}/download/radar.svg")
    assert radar_response.status_code == 200
    assert b"<svg" in radar_response.data


def test_download_succeeds_without_visiting_result_first(app, logged_in_client):
    # Regression test: /download used to assume /result had already run and
    # written report.md/radar.svg to disk, so a bookmarked/direct download
    # link on a freshly-completed assessment crashed with a 500.
    aid = _new_assessment(app)
    _answer_all_steps(logged_in_client, app, aid)

    report_response = logged_in_client.get(f"/assessments/{aid}/download/report.md")
    assert report_response.status_code == 200
    assert b"OWASP SAMM" in report_response.data

    radar_response = logged_in_client.get(f"/assessments/{aid}/download/radar.svg")
    assert radar_response.status_code == 200
    assert b"<svg" in radar_response.data
