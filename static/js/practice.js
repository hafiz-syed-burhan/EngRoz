/*
 * practice.js
 * -----------
 * Drives the typing-practice mode: shows the target English text
 * with live correct/incorrect character highlighting as the learner
 * types, tracks elapsed time, computes accuracy, and on "Finish"
 * posts a PracticeLog to /api/progress/log (mode="typing") which is
 * what feeds the streak and dashboard.
 */

requireAuthOrRedirect();

const PARAGRAPH_ID = Number(window.location.pathname.split("/").pop());
document.getElementById("backLink").href = `/paragraphs/${PARAGRAPH_ID}`;

let targetText = "";
let startTime = null;
let finished = false;

function renderDiff(typed) {
  const targetEl = document.getElementById("targetText");
  let html = "";
  for (let i = 0; i < targetText.length; i++) {
    const targetChar = targetText[i];
    if (i >= typed.length) {
      html += `<span class="pending">${escapeHtml(targetChar)}</span>`;
    } else if (typed[i] === targetChar) {
      html += `<span class="correct">${escapeHtml(targetChar)}</span>`;
    } else {
      html += `<span class="incorrect">${escapeHtml(targetChar)}</span>`;
    }
  }
  targetEl.innerHTML = html;
}

function escapeHtml(ch) {
  if (ch === "<") return "&lt;";
  if (ch === ">") return "&gt;";
  if (ch === "&") return "&amp;";
  return ch;
}

function computeAccuracy(typed) {
  if (typed.length === 0) return 100;
  let correct = 0;
  const len = Math.min(typed.length, targetText.length);
  for (let i = 0; i < len; i++) {
    if (typed[i] === targetText[i]) correct++;
  }
  return Math.round((correct / typed.length) * 100);
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

let timerInterval = null;
function startTimerIfNeeded() {
  if (startTime) return;
  startTime = Date.now();
  timerInterval = setInterval(() => {
    const elapsed = Math.floor((Date.now() - startTime) / 1000);
    document.getElementById("metricTime").textContent = formatTime(elapsed);
  }, 1000);
}

async function loadTargetText() {
  try {
    const p = await api(`/api/paragraphs/${PARAGRAPH_ID}`);
    targetText = p.english_text.trim();
    renderDiff("");
  } catch (err) {
    toast(err.message, true);
  }
}

const input = document.getElementById("typingInput");
input.addEventListener("input", () => {
  startTimerIfNeeded();
  const typed = input.value;
  renderDiff(typed);

  const accuracy = computeAccuracy(typed);
  document.getElementById("metricAccuracy").textContent = `${accuracy}%`;
  document.getElementById("metricWords").textContent = typed.trim() === "" ? 0 : typed.trim().split(/\s+/).length;

  const finishBtn = document.getElementById("finishBtn");
  finishBtn.disabled = typed.length < targetText.length * 0.6; // allow finishing once mostly typed
});

document.getElementById("finishBtn").addEventListener("click", async () => {
  if (finished) return;
  finished = true;
  clearInterval(timerInterval);

  const elapsedSeconds = startTime ? Math.max(1, Math.floor((Date.now() - startTime) / 1000)) : 60;
  const minutesSpent = Math.max(0.2, Math.round((elapsedSeconds / 60) * 10) / 10);
  const accuracy = computeAccuracy(input.value);

  try {
    await api("/api/progress/log", {
      method: "POST",
      body: JSON.stringify({
        paragraph_id: PARAGRAPH_ID,
        mode: "typing",
        accuracy_percent: accuracy,
        minutes_spent: minutesSpent,
      }),
    });
    toast(`Session saved — ${accuracy}% accuracy!`);
    setTimeout(() => (window.location.href = "/dashboard"), 1200);
  } catch (err) {
    toast(err.message, true);
    finished = false;
  }
});

loadTargetText();
