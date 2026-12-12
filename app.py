"""
app.py
------
AI-Based Interview Preparation Portal — Flask backend.

Run with:
    python app.py

See README.md for full setup instructions.
"""

import os
from functools import wraps
from collections import defaultdict

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash

import database as db
import question_bank
import ai_evaluator

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

QUESTIONS_PER_SESSION = 5


# --------------------------------------------------------------- helpers ---

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def current_user():
    if "user_id" not in session:
        return None
    return db.get_user_by_id(session["user_id"])


# ----------------------------------------------------------------- auth ----

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return render_template("signup.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("signup.html")

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        if db.get_user_by_username(username):
            flash("That username is already taken.", "error")
            return render_template("signup.html")

        if db.get_user_by_email(email):
            flash("An account with that email already exists.", "error")
            return render_template("signup.html")

        user_id = db.create_user(username, email, generate_password_hash(password))
        session["user_id"] = user_id
        session["username"] = username
        flash("Welcome aboard! Your account has been created.", "success")
        return redirect(url_for("dashboard"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = db.get_user_by_username(identifier) or db.get_user_by_email(identifier.lower())

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))

        flash("Invalid username/email or password.", "error")
        return render_template("login.html")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ------------------------------------------------------------ dashboard ----

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    sessions_list = db.get_sessions_for_user(user["id"])
    completed = [s for s in sessions_list if s["status"] == "completed"]

    scores = [s["average_score"] for s in completed if s["average_score"] is not None]
    overall_avg = round(sum(scores) / len(scores), 1) if scores else None

    # weak-area breakdown: average score per category across every answer
    rows = db.get_all_answered_for_user(user["id"])
    by_category = defaultdict(list)
    for r in rows:
        by_category[r["category"]].append(r["score"])

    category_averages = {
        cat: round(sum(vals) / len(vals), 1) for cat, vals in by_category.items() if vals
    }
    weakest_category = min(category_averages, key=category_averages.get) if category_averages else None

    chart_labels = [s["id"] for s in reversed(completed)]
    chart_scores = [s["average_score"] for s in reversed(completed)]

    leaderboard = db.get_leaderboard()

    return render_template(
        "dashboard.html",
        user=user,
        sessions=sessions_list,
        overall_avg=overall_avg,
        category_averages=category_averages,
        weakest_category=weakest_category,
        chart_labels=chart_labels,
        chart_scores=chart_scores,
        leaderboard=leaderboard,
        ai_status=ai_evaluator.ai_provider_status(),
    )


# ------------------------------------------------------------ interview ----

@app.route("/interview/start/<category>", methods=["POST"])
@login_required
def start_interview(category):
    if category not in question_bank.QUESTIONS:
        flash("Unknown interview category.", "error")
        return redirect(url_for("dashboard"))

    questions = question_bank.get_random_questions(category, QUESTIONS_PER_SESSION)
    session_id = db.create_session(session["user_id"], category, len(questions))

    for idx, q in enumerate(questions):
        db.add_answer(session_id, idx, q)

    return redirect(url_for("interview", session_id=session_id))


@app.route("/interview/<int:session_id>")
@login_required
def interview(session_id):
    interview_session = db.get_session(session_id)
    if not interview_session or interview_session["user_id"] != session["user_id"]:
        flash("Interview session not found.", "error")
        return redirect(url_for("dashboard"))

    if interview_session["status"] == "completed":
        return redirect(url_for("result", session_id=session_id))

    answers = db.get_answers_for_session(session_id)
    return render_template(
        "interview.html",
        interview_session=interview_session,
        questions=[dict(a) for a in answers],
    )


@app.route("/api/answer", methods=["POST"])
@login_required
def api_submit_answer():
    data = request.get_json(force=True)
    answer_id = data.get("answer_id")
    answer_text = (data.get("answer_text") or "").strip()
    time_taken = data.get("time_taken_seconds", 0)

    conn = db.get_connection()
    row = conn.execute("SELECT * FROM answers WHERE id = ?", (answer_id,)).fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "Answer slot not found."}), 404

    interview_session = db.get_session(row["session_id"])
    if not interview_session or interview_session["user_id"] != session["user_id"]:
        return jsonify({"error": "Not authorized."}), 403

    if not answer_text:
        return jsonify({"error": "Answer cannot be empty."}), 400

    result = ai_evaluator.evaluate_answer(
        interview_session["category"], row["question_text"], answer_text
    )

    db.submit_answer(
        answer_id, answer_text, result["score"], result["feedback"], result["tips"], time_taken
    )

    # check if this was the last question in the session
    all_answers = db.get_answers_for_session(row["session_id"])
    remaining = [a for a in all_answers if a["answer_text"] is None]
    session_complete = len(remaining) == 0

    if session_complete:
        scored = [a["score"] for a in all_answers if a["score"] is not None]
        avg = round(sum(scored) / len(scored), 1) if scored else 0
        db.complete_session(row["session_id"], avg)

    next_question = None
    if not session_complete:
        upcoming = [a for a in all_answers if a["answer_text"] is None]
        upcoming.sort(key=lambda a: a["order_index"])
        next_question = dict(upcoming[0])

    return jsonify({
        "score": result["score"],
        "feedback": result["feedback"],
        "tips": result["tips"],
        "session_complete": session_complete,
        "next_question": next_question,
        "redirect_url": url_for("result", session_id=row["session_id"]) if session_complete else None,
    })


@app.route("/result/<int:session_id>")
@login_required
def result(session_id):
    interview_session = db.get_session(session_id)
    if not interview_session or interview_session["user_id"] != session["user_id"]:
        flash("Interview session not found.", "error")
        return redirect(url_for("dashboard"))

    answers = db.get_answers_for_session(session_id)
    scored_answers = [a for a in answers if a["score"] is not None]

    if scored_answers:
        best = max(scored_answers, key=lambda a: a["score"])
        worst = min(scored_answers, key=lambda a: a["score"])
    else:
        best = worst = None

    return render_template(
        "result.html",
        interview_session=interview_session,
        answers=[dict(a) for a in answers],
        best=dict(best) if best else None,
        worst=dict(worst) if worst else None,
    )


# ------------------------------------------------------------- API misc ----

@app.route("/api/leaderboard")
@login_required
def api_leaderboard():
    return jsonify([dict(r) for r in db.get_leaderboard()])


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
