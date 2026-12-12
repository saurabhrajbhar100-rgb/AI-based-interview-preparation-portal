# AI-Based Interview Preparation Portal

A full-stack web app for practicing HR, Technical, and Aptitude interviews.
Answers are scored 0–10 with AI-generated feedback and improvement tips,
tracked over time on a personal dashboard.

## Stack

- **Frontend:** HTML, CSS, vanilla JavaScript (Jinja2 templates rendered by Flask), Chart.js for the progress chart
- **Backend:** Python 3 + Flask
- **Database:** SQLite (file-based, zero setup)
- **AI:** OpenAI or Google Gemini API (optional) with an offline heuristic scorer as a built-in fallback

## Project structure

```
interview-portal/
├── app.py                 # Flask routes, auth, session/answer flow
├── database.py             # SQLite schema + data access helpers
├── question_bank.py        # Static question pools per category
├── ai_evaluator.py         # AI scoring (OpenAI / Gemini / heuristic fallback)
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── interview.html
│   └── result.html
└── static/
    ├── css/style.css
    └── js/
        ├── dashboard.js
        ├── interview.js
        └── result.js
```

## 1. Setup

```bash
cd interview-portal
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. (Optional) Connect a real AI provider

The app works fully offline out of the box using a built-in heuristic
scorer (keyword relevance, structure, and length signals) so you can run
and grade it with no API key at all.

To use real AI scoring, set **one** of these before starting the server:

```bash
# OpenAI
export OPENAI_API_KEY="sk-..."
export OPENAI_MODEL="gpt-4o-mini"        # optional, this is the default

# or Google Gemini
export GEMINI_API_KEY="AIza..."
export GEMINI_MODEL="gemini-1.5-flash"   # optional, this is the default
```

On Windows (PowerShell): `$env:OPENAI_API_KEY="sk-..."`

The active engine is shown at the bottom of the dashboard's leaderboard
card so you can confirm which mode you're running in.

## 3. Run

```bash
python app.py
```

The app starts on **http://localhost:5000** and creates
`interview_portal.db` automatically on first run.

## 4. Using the app

1. Sign up for an account (stored locally in SQLite, password hashed with Werkzeug).
2. From the dashboard, pick a track: **HR**, **Technical**, or **Aptitude**.
3. Answer 5 questions one at a time in the chat-style interview screen.
   - Type your answer, or click the 🎙️ mic to dictate it (Chrome/Edge speech recognition).
   - A timer tracks how long you spend on each question.
4. After each answer, the AI panel returns a score (0–10), feedback, and a
   concrete improvement tip before showing the next question.
5. After the final question you're redirected to the **Result** page with a
   full breakdown, your strongest and weakest answers, and an overall score dial.
6. The **Dashboard** shows your score trend over time, a per-category
   breakdown that highlights your weakest area, your session history, and a
   leaderboard across all users.

## Notes

- All passwords are hashed with `werkzeug.security` — never stored in plain text.
- `SECRET_KEY` defaults to a dev value; set your own via the `SECRET_KEY`
  environment variable before deploying anywhere real.
- SQLite is great for local use and demos; swap `database.py` for a
  Postgres/MySQL connection string if you need multi-user production scale.
