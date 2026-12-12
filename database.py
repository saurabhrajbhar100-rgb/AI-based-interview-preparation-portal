"""
database.py
-----------
Small, dependency-free data access layer built on Python's built-in sqlite3
module. Every function opens its own short-lived connection, which keeps
things simple and safe for Flask's request-per-thread model.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "interview_portal.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they do not already exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS interview_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'in_progress',
            total_questions INTEGER NOT NULL DEFAULT 5,
            average_score REAL,
            created_at TEXT NOT NULL,
            completed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            order_index INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            answer_text TEXT,
            score REAL,
            feedback TEXT,
            tips TEXT,
            time_taken_seconds INTEGER,
            created_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def now():
    return datetime.utcnow().isoformat()


# ---------------------------------------------------------------- users ----

def create_user(username, email, password_hash):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (username, email, password_hash, now()),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id


def get_user_by_username(username):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row


def get_user_by_email(email):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row


def get_user_by_id(user_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return row


# ------------------------------------------------------------ sessions ----

def create_session(user_id, category, total_questions):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO interview_sessions (user_id, category, total_questions, created_at) "
        "VALUES (?, ?, ?, ?)",
        (user_id, category, total_questions, now()),
    )
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id


def get_session(session_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM interview_sessions WHERE id = ?", (session_id,)).fetchone()
    conn.close()
    return row


def get_sessions_for_user(user_id, limit=50):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM interview_sessions WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return rows


def complete_session(session_id, average_score):
    conn = get_connection()
    conn.execute(
        "UPDATE interview_sessions SET status = 'completed', average_score = ?, completed_at = ? "
        "WHERE id = ?",
        (average_score, now(), session_id),
    )
    conn.commit()
    conn.close()


# ------------------------------------------------------------- answers ----

def add_answer(session_id, order_index, question_text):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO answers (session_id, order_index, question_text, created_at) "
        "VALUES (?, ?, ?, ?)",
        (session_id, order_index, question_text, now()),
    )
    conn.commit()
    answer_id = cur.lastrowid
    conn.close()
    return answer_id


def submit_answer(answer_id, answer_text, score, feedback, tips, time_taken_seconds):
    conn = get_connection()
    conn.execute(
        "UPDATE answers SET answer_text = ?, score = ?, feedback = ?, tips = ?, "
        "time_taken_seconds = ? WHERE id = ?",
        (answer_text, score, feedback, tips, time_taken_seconds, answer_id),
    )
    conn.commit()
    conn.close()


def get_answers_for_session(session_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM answers WHERE session_id = ? ORDER BY order_index ASC",
        (session_id,),
    ).fetchall()
    conn.close()
    return rows


def get_all_answered_for_user(user_id):
    """Used to compute weak-area breakdown across every completed session."""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT s.category AS category, a.score AS score
        FROM answers a
        JOIN interview_sessions s ON a.session_id = s.id
        WHERE s.user_id = ? AND a.score IS NOT NULL
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def get_leaderboard(limit=10):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT u.username AS username,
               ROUND(AVG(s.average_score), 2) AS avg_score,
               COUNT(s.id) AS sessions_completed
        FROM interview_sessions s
        JOIN users u ON s.user_id = u.id
        WHERE s.status = 'completed'
        GROUP BY u.id
        ORDER BY avg_score DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return rows
