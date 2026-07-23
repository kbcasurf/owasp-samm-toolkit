from samm_tool.webapp import db


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_empty_dashboard_shows_no_assessments_message(logged_in_client):
    response = logged_in_client.get("/")
    assert response.status_code == 200
    assert "Nenhuma avaliação concluída".encode("utf-8") in response.data
    assert b"Continuar" not in response.data


def test_dashboard_shows_continue_button_for_in_progress_assessment(app, logged_in_client):
    conn = db.get_connection(app.config["DATABASE"])
    user = db.get_user_by_email(conn, "ana@example.com")
    aid = db.create_assessment(conn, user["id"], "TargetOrg", "ProjX", "Bob", "2026-07-22")
    conn.close()

    response = logged_in_client.get("/")
    assert response.status_code == 200
    assert b"Continuar" in response.data
    assert f"/assessments/{aid}/questionnaire".encode("utf-8") in response.data


def test_dashboard_lists_completed_assessments(app, logged_in_client):
    conn = db.get_connection(app.config["DATABASE"])
    user = db.get_user_by_email(conn, "ana@example.com")
    aid = db.create_assessment(conn, user["id"], "TargetOrg", "ProjX", "Bob", "2026-07-22")
    db.mark_completed(conn, aid)
    conn.close()

    response = logged_in_client.get("/")
    assert response.status_code == 200
    assert b"TargetOrg" in response.data
    assert f"/assessments/{aid}/result".encode("utf-8") in response.data
