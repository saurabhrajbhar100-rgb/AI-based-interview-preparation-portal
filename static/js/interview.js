// interview.js — drives the chat-style mock interview experience

(function () {
  const shell = document.querySelector(".interview-shell");
  const sessionId = shell.dataset.sessionId;
  const total = parseInt(shell.dataset.total, 10);

  const chatWindow = document.getElementById("chatWindow");
  const form = document.getElementById("answerForm");
  const input = document.getElementById("answerInput");
  const sendBtn = document.getElementById("sendBtn");
  const micBtn = document.getElementById("micBtn");
  const micHint = document.getElementById("micHint");
  const qCurrentEl = document.getElementById("qCurrent");
  const progressFill = document.getElementById("progressFill");
  const timerDisplay = document.getElementById("timerDisplay");

  const questions = JSON.parse(document.getElementById("questionData").textContent);
  let queue = questions.filter((q) => q.answer_text === null).sort((a, b) => a.order_index - b.order_index);
  let answeredCount = questions.length - queue.length;
  let current = null;

  let seconds = 0;
  let timerInterval = null;

  function startTimer() {
    stopTimer();
    seconds = 0;
    updateTimerDisplay();
    timerInterval = setInterval(() => {
      seconds += 1;
      updateTimerDisplay();
    }, 1000);
  }

  function stopTimer() {
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = null;
  }

  function updateTimerDisplay() {
    const m = String(Math.floor(seconds / 60)).padStart(2, "0");
    const s = String(seconds % 60).padStart(2, "0");
    timerDisplay.textContent = `${m}:${s}`;
    timerDisplay.classList.toggle("is-warning", seconds >= 120);
  }

  function scrollToBottom() {
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function addAiMessage(text) {
    const el = document.createElement("div");
    el.className = "msg ai";
    el.innerHTML = `<div class="msg-avatar">🤖</div><div class="msg-bubble"></div>`;
    el.querySelector(".msg-bubble").textContent = text;
    chatWindow.appendChild(el);
    scrollToBottom();
  }

  function addUserMessage(text) {
    const el = document.createElement("div");
    el.className = "msg user";
    el.innerHTML = `<div class="msg-avatar">🙂</div><div class="msg-bubble"></div>`;
    el.querySelector(".msg-bubble").textContent = text;
    chatWindow.appendChild(el);
    scrollToBottom();
  }

  function addFeedback(score, feedback, tips) {
    const band = score >= 7 ? "good" : score >= 4 ? "mid" : "low";
    const el = document.createElement("div");
    el.className = "msg-feedback";
    el.innerHTML = `
      <div class="feedback-score-row">
        <span class="score-badge score-${band}">${score}/10</span>
        <strong>AI evaluation</strong>
      </div>
      <div class="feedback-label">Feedback</div>
      <p></p>
      <div class="feedback-label">Suggestion</div>
      <p></p>
    `;
    const ps = el.querySelectorAll("p");
    ps[0].textContent = feedback;
    ps[1].textContent = tips;
    chatWindow.appendChild(el);
    scrollToBottom();
  }

  function updateProgress() {
    qCurrentEl.textContent = Math.min(answeredCount + 1, total);
    progressFill.style.width = `${(answeredCount / total) * 100}%`;
  }

  function askNext() {
    if (queue.length === 0) return;
    current = queue.shift();
    updateProgress();
    addAiMessage(current.question_text);
    startTimer();
  }

  async function submitAnswer(text) {
    sendBtn.disabled = true;
    input.disabled = true;
    stopTimer();

    try {
      const res = await fetch("/api/answer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          answer_id: current.id,
          answer_text: text,
          time_taken_seconds: seconds,
        }),
      });
      const data = await res.json();

      if (!res.ok) {
        addAiMessage(`Something went wrong: ${data.error || "please try again."}`);
        sendBtn.disabled = false;
        input.disabled = false;
        return;
      }

      addFeedback(data.score, data.feedback, data.tips);
      answeredCount += 1;
      updateProgress();

      if (data.session_complete) {
        addAiMessage("That's a wrap! Calculating your full report...");
        setTimeout(() => {
          window.location.href = data.redirect_url;
        }, 1400);
        return;
      }

      if (data.next_question) {
        // sync local queue with the server's authoritative next question
        queue = queue.filter((q) => q.id !== data.next_question.id);
        queue.unshift(data.next_question);
        setTimeout(askNext, 500);
      }

      sendBtn.disabled = false;
      input.disabled = false;
      input.value = "";
      input.focus();
    } catch (err) {
      addAiMessage("Network error — please check your connection and try again.");
      sendBtn.disabled = false;
      input.disabled = false;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || !current) return;
    addUserMessage(text);
    submitAnswer(text);
  });

  // ---- voice input (speech-to-text), optional advanced feature ----
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRecognition) {
    const recognizer = new SpeechRecognition();
    recognizer.lang = "en-US";
    recognizer.interimResults = false;
    recognizer.maxAlternatives = 1;
    let recording = false;

    micBtn.addEventListener("click", () => {
      if (recording) {
        recognizer.stop();
        return;
      }
      recognizer.start();
      recording = true;
      micBtn.classList.add("is-recording");
    });

    recognizer.addEventListener("result", (e) => {
      const transcript = e.results[0][0].transcript;
      input.value = (input.value + " " + transcript).trim();
    });

    recognizer.addEventListener("end", () => {
      recording = false;
      micBtn.classList.remove("is-recording");
    });

    recognizer.addEventListener("error", () => {
      recording = false;
      micBtn.classList.remove("is-recording");
    });
  } else {
    micBtn.disabled = true;
    micHint.textContent = "Voice input isn't supported in this browser — try Chrome or Edge, or just type your answer.";
  }

  // kick things off
  addAiMessage(`Let's get started. I'll ask you ${total} questions — take your time and answer as you would in a real interview.`);
  updateProgress();
  setTimeout(askNext, 600);
})();
