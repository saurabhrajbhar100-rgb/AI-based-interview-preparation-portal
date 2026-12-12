// result.js — animates the overall-score readiness dial on the results page

document.addEventListener("DOMContentLoaded", () => {
  const dialEl = document.getElementById("resultDial");
  const circle = document.getElementById("dialProgressResult");
  if (!dialEl || !circle) return;

  const score = parseFloat(dialEl.dataset.score) || 0;
  const circumference = 2 * Math.PI * 52;
  const pct = Math.max(0, Math.min(1, score / 10));
  const offset = circumference - pct * circumference;

  let color = "#5EEAD4";
  if (score < 4) color = "#F87171";
  else if (score < 7) color = "#FBBF24";
  circle.style.stroke = color;

  requestAnimationFrame(() => {
    circle.style.strokeDashoffset = offset;
  });
});
