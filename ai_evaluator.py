"""
ai_evaluator.py
----------------
Wraps the "AI analyzes the answer" requirement.

If an API key is present in the environment, real calls are made to either
OpenAI or Google Gemini (whichever key is set). If no key is configured the
module falls back to a transparent, deterministic heuristic scorer so the
whole application still runs end-to-end out of the box for local
development, demos, and grading.

Swap in your own key by setting one of these environment variables before
starting the Flask app:

    export OPENAI_API_KEY="sk-..."          # uses gpt-4o-mini by default
    export GEMINI_API_KEY="AIza..."         # uses gemini-1.5-flash by default
"""

import os
import re
import json
import requests

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
GEMINI_API_KEY = os.environ.get("", "").strip()

OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

EVAL_PROMPT_TEMPLATE = """You are a strict but supportive interview coach.
Evaluate this interview answer and give score, feedback, and improvement tips.

Interview category: {category}
Question: {question}
Candidate's answer: {answer}

Respond ONLY with valid JSON in exactly this shape, no markdown fences, no commentary:
{{
  "score": <integer 0-10>,
  "feedback": "<2-3 sentences on what was good and what was missing>",
  "tips": "<1-2 concrete, actionable suggestions to improve this answer>"
}}
"""


def _parse_json_response(text):
    """Best-effort extraction of the JSON object from a model response."""
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    data = json.loads(text)
    score = float(data.get("score", 0))
    score = max(0, min(10, score))
    return {
        "score": round(score, 1),
        "feedback": str(data.get("feedback", "")).strip(),
        "tips": str(data.get("tips", "")).strip(),
        "source": "ai",
    }


def _call_openai(prompt):
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": OPENAI_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
            "max_tokens": 400,
        },
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return _parse_json_response(content)


def _call_gemini(prompt):
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    resp = requests.post(
        url,
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return _parse_json_response(content)


# ------------------------------------------------------- heuristic fallback

FILLER_WORDS = {"um", "uh", "like", "you know", "sort of", "kind of", "basically"}

CATEGORY_KEYWORDS = {
    "HR": ["team", "leadership", "communication", "goal", "challenge", "learned",
           "result", "collaborat", "responsib", "improve"],
    "Technical": ["complexity", "algorithm", "database", "design", "scale", "system",
                  "code", "test", "performance", "architecture", "data"],
    "Aptitude": ["calculate", "equation", "ratio", "percent", "solve", "formula",
                 "therefore", "answer", "total", "average"],
}


def _heuristic_evaluate(category, question, answer):
    answer = (answer or "").strip()
    word_count = len(answer.split())

    if word_count == 0:
        return {
            "score": 0.0,
            "feedback": "No answer was submitted, so there is nothing to evaluate.",
            "tips": "Try answering out loud first, then write down the key points before typing a full response.",
            "source": "heuristic",
        }

    score = 4.0

    # length signal: too short answers rarely demonstrate depth
    if word_count >= 120:
        score += 2.5
    elif word_count >= 60:
        score += 2.0
    elif word_count >= 25:
        score += 1.0
    else:
        score -= 1.0

    # structure signal: multiple sentences suggest a structured answer
    sentence_count = len(re.findall(r"[.!?]+", answer))
    if sentence_count >= 3:
        score += 1.0

    # keyword relevance signal
    lower = answer.lower()
    keywords = CATEGORY_KEYWORDS.get(category, [])
    hits = sum(1 for kw in keywords if kw in lower)
    score += min(hits, 4) * 0.4

    # filler word penalty
    filler_hits = sum(lower.count(f) for f in FILLER_WORDS)
    score -= min(filler_hits, 3) * 0.3

    # specific example bonus (numbers, "for example", "I")
    if re.search(r"\bfor example\b|\be\.g\.\b|\bfor instance\b", lower):
        score += 0.5
    if re.search(r"\d", answer):
        score += 0.3

    score = max(0.0, min(10.0, round(score, 1)))

    if score >= 8:
        feedback = "Strong, well-structured answer with good relevant detail and clear examples."
        tips = "Keep this up — consider quantifying your impact even further with concrete metrics."
    elif score >= 6:
        feedback = "Solid answer that covers the core idea, but it could go deeper with more specific detail."
        tips = "Add a concrete example (a project, number, or outcome) to make the answer more convincing."
    elif score >= 4:
        feedback = "The answer touches the topic but feels underdeveloped or lacks structure."
        tips = "Use a clear structure such as Situation → Action → Result, and expand each part with specifics."
    else:
        feedback = "The answer is too brief or off-topic to demonstrate strong competency here."
        tips = "Re-read the question carefully, outline 2-3 key points first, then write 3-5 full sentences."

    return {
        "score": score,
        "feedback": feedback,
        "tips": tips,
        "source": "heuristic",
    }


def evaluate_answer(category, question, answer):
    """
    Main entry point. Tries a real AI provider if configured, and always
    falls back to the heuristic scorer on any error so the interview flow
    never breaks.
    """
    prompt = EVAL_PROMPT_TEMPLATE.format(category=category, question=question, answer=answer)

    if OPENAI_API_KEY:
        try:
            return _call_openai(prompt)
        except Exception:
            pass

    if GEMINI_API_KEY:
        try:
            return _call_gemini(prompt)
        except Exception:
            pass

    return _heuristic_evaluate(category, question, answer)


def ai_provider_status():
    if OPENAI_API_KEY:
        return "OpenAI (%s)" % OPENAI_MODEL
    if GEMINI_API_KEY:
        return "Gemini (%s)" % GEMINI_MODEL
    return "Offline heuristic scorer (no API key configured)"
