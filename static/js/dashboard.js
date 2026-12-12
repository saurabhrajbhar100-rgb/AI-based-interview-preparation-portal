// dashboard.js — readiness dial animation + progress line chart

document.addEventListener("DOMContentLoaded", () => {
  animateDial("dialProgress", document.getElementById("readinessDial"));
  renderProgressChart();
});

function animateDial(circleId, dialEl) {
  if (!dialEl) return;
  const circle = document.getElementById(circleId);
  if (!circle) return;

  const score = parseFloat(dialEl.dataset.score) || 0;
  const circumference = 2 * Math.PI * 52; // r=52
  const pct = Math.max(0, Math.min(1, score / 10));
  const offset = circumference - pct * circumference;

  // color by score band
  let color = "#5EEAD4";
  if (score < 4) color = "#F87171";
  else if (score < 7) color = "#FBBF24";
  circle.style.stroke = color;

  requestAnimationFrame(() => {
    circle.style.strokeDashoffset = offset;
  });
}

function renderProgressChart() {
  const canvas = document.getElementById("progressChart");
  if (!canvas || typeof Chart === "undefined") return;

  const labels = (window.__chartLabels || []).map((id) => `#${id}`);
  const scores = window.__chartScores || [];

  if (scores.length === 0) {
    const ctx = canvas.getContext("2d");
    ctx.font = "13px Inter";
    ctx.fillStyle = "#8B93A7";
    ctx.fillText("Complete a session to see your trend line here.", 10, 70);
    return;
  }

  new Chart(canvas.getContext("2d"), {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: "Average score",
        data: scores,
        borderColor: "#5EEAD4",
        backgroundColor: "rgba(94,234,212,0.12)",
        pointBackgroundColor: "#5EEAD4",
        borderWidth: 2,
        tension: 0.35,
        fill: true,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          min: 0,
          max: 10,
          grid: { color: "#1E2330" },
          ticks: { color: "#8B93A7" },
        },
        x: {
          grid: { display: false },
          ticks: { color: "#8B93A7" },
        },
      },
    },
  });
}
