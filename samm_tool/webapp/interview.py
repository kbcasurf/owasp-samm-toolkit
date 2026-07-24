"""Routes for the interview flow: questionnaire, results, downloads."""

import os

from flask import Blueprint, abort, current_app, redirect, render_template, request, send_file
from flask import session, url_for

from . import db as webapp_db
from .auth import login_required, validate_csrf
from .. import model, radar, report, roadmap, scoring

bp = Blueprint("interview", __name__)

_LEVEL_LABELS = [
    (0.0, "Não"),
    (0.25, "Pouco"),
    (0.5, "Parcialmente"),
    (0.75, "Majoritariamente"),
    (1.0, "Sim"),
]


def _conn():
    return webapp_db.get_connection(current_app.config["DATABASE"])


@bp.route("/")
@login_required
def dashboard():
    conn = _conn()
    try:
        completed = webapp_db.list_completed_assessments(conn, session["user_id"])
        in_progress = webapp_db.get_in_progress_assessment(conn, session["user_id"])
    finally:
        conn.close()
    return render_template("dashboard.html", completed=completed, in_progress=in_progress)


def _owned_assessment_or_404(conn, assessment_id):
    row = webapp_db.get_assessment(conn, assessment_id)
    if row is None or row["user_id"] != session["user_id"]:
        abort(404)
    return row


def _render_question(row, step, total, answers, error):
    code, stream = webapp_db.QUESTION_SEQUENCE[step]
    return render_template(
        "questionnaire.html",
        assessment=row,
        step=step,
        total=total,
        code=code,
        stream=stream,
        stream_name=model.stream_name(code, stream),
        practice_name=model.practice_name(code),
        objectives={lvl: model.level_objective(code, stream, lvl) for lvl in model.LEVELS},
        answers=answers,
        levels=model.LEVELS,
        level_labels=_LEVEL_LABELS,
        error=error,
    )


@bp.route("/assessments/new", methods=["GET", "POST"])
@login_required
def new_assessment():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token")):
            return "Invalid CSRF token", 400

        organization = request.form.get("organization", "").strip()
        project = request.form.get("project", "").strip()
        interviewee = request.form.get("interviewee", "").strip()
        assessment_date = request.form.get("assessment_date", "").strip()

        if not all([organization, project, interviewee, assessment_date]):
            return render_template(
                "new_assessment.html", error="Please fill in all fields."
            )

        conn = _conn()
        try:
            assessment_id = webapp_db.create_assessment(
                conn, session["user_id"], organization, project, interviewee,
                assessment_date
            )
        finally:
            conn.close()
        return redirect(
            url_for("interview.questionnaire", assessment_id=assessment_id, step=0)
        )

    return render_template("new_assessment.html", error=None)


@bp.route("/assessments/<int:assessment_id>/questionnaire", methods=["GET", "POST"])
@login_required
def questionnaire(assessment_id):
    conn = _conn()
    try:
        row = _owned_assessment_or_404(conn, assessment_id)
        total = len(webapp_db.QUESTION_SEQUENCE)

        if row["status"] == "completed":
            return redirect(url_for("interview.result", assessment_id=assessment_id))

        if request.method == "POST":
            if not validate_csrf(request.form.get("csrf_token")):
                return "Invalid CSRF token", 400

            step = request.form.get("step", type=int)
            if step is None or not (0 <= step < total):
                return "Invalid step", 400

            code, stream = webapp_db.QUESTION_SEQUENCE[step]
            values = {}
            error = None
            for level in model.LEVELS:
                raw = request.form.get(f"level_{level}")
                try:
                    value = float(raw)
                except (TypeError, ValueError):
                    value = None
                if value not in webapp_db.ALLOWED_VALUES:
                    error = "Selecione uma resposta válida para cada nível."
                    break
                values[level] = value

            if error:
                return _render_question(row, step, total, values, error)

            for level, value in values.items():
                webapp_db.upsert_answer(conn, assessment_id, code, stream, level, value)

            if step + 1 >= total:
                webapp_db.mark_completed(conn, assessment_id)
                return redirect(url_for("interview.result", assessment_id=assessment_id))
            return redirect(
                url_for("interview.questionnaire", assessment_id=assessment_id, step=step + 1)
            )

        step = request.args.get("step", type=int)
        if step is None:
            step = webapp_db.next_unanswered_step(conn, assessment_id) or 0
        step = max(0, min(step, total - 1))

        code, stream = webapp_db.QUESTION_SEQUENCE[step]
        existing = webapp_db.get_answers_for_stream(conn, assessment_id, code, stream)
        return _render_question(row, step, total, existing, None)
    finally:
        conn.close()


def _ensure_reports_generated(conn, row):
    """Compute scores/roadmap, render radar.svg + report.md, and write both to disk.

    Used by both `result()` (which always regenerates, by design, on every GET)
    and `download()` (which only needs to generate on demand, if the files are
    missing). Returns the values `result()`'s template needs.
    """
    assessment_id = row["id"]
    answers = webapp_db.get_all_answers(conn, assessment_id)
    assessor = webapp_db.get_user_by_id(conn, row["user_id"])

    targets = roadmap.uniform_target(2.0)
    overall = scoring.overall_score(answers)
    function_scores = scoring.function_scores(answers)
    practice_scores = scoring.practice_scores(answers)
    items = roadmap.build(answers, targets)

    target_by_function = {
        f: sum(targets[c] for c in model.practices_in(f)) / len(model.practices_in(f))
        for f in model.BUSINESS_FUNCTIONS
    }
    radar_svg = radar.render(function_scores, targets=target_by_function)

    outdir = os.path.join(current_app.instance_path, "reports", str(assessment_id))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "radar.svg"), "w", encoding="utf-8") as fh:
        fh.write(radar_svg)

    meta = {
        "organization": row["organization"],
        "assessor": assessor["name"],
        "date": row["assessment_date"],
    }
    markdown_report = report.render_markdown(meta, answers, targets, radar_filename="radar.svg")
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(markdown_report)

    return {
        "overall": overall,
        "function_scores": function_scores,
        "practice_scores": practice_scores,
        "items": items,
        "radar_svg": radar_svg,
    }


@bp.route("/assessments/<int:assessment_id>/result")
@login_required
def result(assessment_id):
    conn = _conn()
    try:
        row = _owned_assessment_or_404(conn, assessment_id)
        if row["status"] != "completed":
            return redirect(url_for("interview.questionnaire", assessment_id=assessment_id))
        data = _ensure_reports_generated(conn, row)
    finally:
        conn.close()

    return render_template(
        "result.html",
        assessment=row,
        overall=data["overall"],
        function_scores=data["function_scores"],
        practice_scores=data["practice_scores"],
        business_functions=model.BUSINESS_FUNCTIONS,
        practice_codes=model.practice_codes(),
        practice_name=model.practice_name,
        items=data["items"],
        radar_svg=data["radar_svg"],
    )


@bp.route("/assessments/<int:assessment_id>/download/<string:kind>")
@login_required
def download(assessment_id, kind):
    if kind not in ("report.md", "radar.svg"):
        abort(404)
    conn = _conn()
    try:
        row = _owned_assessment_or_404(conn, assessment_id)
        if row["status"] != "completed":
            abort(404)
        path = os.path.join(current_app.instance_path, "reports", str(assessment_id), kind)
        if not os.path.exists(path):
            # Files are normally produced as a side effect of viewing /result, but
            # a direct/bookmarked download link may arrive before that ever ran.
            _ensure_reports_generated(conn, row)
    finally:
        conn.close()
    return send_file(path, as_attachment=True)
