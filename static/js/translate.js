/*
 * translate.js
 * ------------
 * Drives the "Translate it yourself" mode: the learner sees only the
 * Roman Urdu paragraph, writes their own English translation, and on
 * submit the server (app/routers/paragraphs.py::check_translation)
 * word-diffs their attempt against the official English text. This
 * is the actual "you translate, I correct your mistakes" exercise —
 * distinct from the typing mode, which just measures copy-typing
 * speed/accuracy against text that's already shown.
 */

requireAuthOrRedirect();

const PARAGRAPH_ID = Number(window.location.pathname.split("/").pop());
document.getElementById("backLink").href = `/paragraphs/${PARAGRAPH_ID}`;

let startTime = Date.now();

async function loadParagraph() {
  try {
    const p = await api(`/api/paragraphs/${PARAGRAPH_ID}`);
    document.getElementById("ruText").textContent = p.roman_urdu_text;
  } catch (err) {
    toast(err.message, true);
  }
}

function renderDiff(wordDiff) {
  const colors = {
    correct: "var(--success)",
    wrong: "var(--danger)",
    missing: "var(--danger)",
    extra: "var(--accent)",
  };
  const symbols = {
    wrong: "̶",
    missing: "̶",
  };
  const html = wordDiff
    .map((item) => {
      const color = colors[item.status] || "var(--ink)";
      const strike = item.status === "missing" ? "text-decoration:line-through;" : "";
      const hintTitle = item.hint ? ` title="Possible issue: ${item.hint}"` : "";
      const hintMark = item.hint ? ` <span style="font-size:0.7em;opacity:0.7;">(${item.hint}?)</span>` : "";
      return `<span style="color:${color};${strike}"${hintTitle}>${item.word}</span>${hintMark}`;
    })
    .join(" ");
  document.getElementById("diffDisplay").innerHTML = html;
}

document.getElementById("checkBtn").addEventListener("click", async () => {
  const input = document.getElementById("translationInput");
  const text = input.value.trim();
  if (text.length < 3) {
    toast("Pehle apna translation likho", true);
    return;
  }

  const checkBtn = document.getElementById("checkBtn");
  checkBtn.disabled = true;
  checkBtn.textContent = "Checking...";

  try {
    const result = await api(`/api/paragraphs/${PARAGRAPH_ID}/check-translation`, {
      method: "POST",
      body: JSON.stringify({ user_translation: text }),
    });

    document.getElementById("accuracyValue").textContent = `${result.accuracy_percent}%`;
    renderDiff(result.word_diff);
    document.getElementById("officialText").textContent = result.official_translation;

    document.getElementById("inputStage").style.display = "none";
    document.getElementById("resultStage").style.display = "block";

    const minutesSpent = Math.max(0.2, Math.round(((Date.now() - startTime) / 60000) * 10) / 10);
    await api("/api/progress/log", {
      method: "POST",
      body: JSON.stringify({
        paragraph_id: PARAGRAPH_ID,
        mode: "translate",
        accuracy_percent: result.accuracy_percent,
        minutes_spent: minutesSpent,
      }),
    });
  } catch (err) {
    toast(err.message, true);
  } finally {
    checkBtn.disabled = false;
    checkBtn.textContent = "Check my translation";
  }
});

document.getElementById("tryAgainBtn").addEventListener("click", () => {
  document.getElementById("translationInput").value = "";
  document.getElementById("inputStage").style.display = "block";
  document.getElementById("resultStage").style.display = "none";
  startTime = Date.now();
});

loadParagraph();

// ---------- Voice input (Web Speech API) ----------
// Chrome/Edge ship a built-in speech recognizer (no API key, but it
// does need internet since recognition runs on Google's servers).
// Other browsers (Firefox, Safari) don't support this reliably, so
// we hide the mic button entirely there instead of showing a button
// that silently fails.
(function setupVoiceInput() {
  const micBtn = document.getElementById("micBtn");
  const micStatus = document.getElementById("micStatus");
  const input = document.getElementById("translationInput");

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    micBtn.style.display = "none";
    return;
  }

  const recognizer = new SpeechRecognition();
  recognizer.lang = "en-US";
  recognizer.continuous = true;
  recognizer.interimResults = true;

  let isListening = false;
  let baseText = "";

  recognizer.addEventListener("result", (event) => {
    let finalTranscript = "";
    let interimTranscript = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const transcript = event.results[i][0].transcript;
      if (event.results[i].isFinal) {
        finalTranscript += transcript;
      } else {
        interimTranscript += transcript;
      }
    }
    if (finalTranscript) {
      baseText = (baseText + " " + finalTranscript).trim();
    }
    input.value = (baseText + " " + interimTranscript).trim();
  });

  recognizer.addEventListener("error", (event) => {
    micStatus.textContent = event.error === "not-allowed" ? "Microphone access denied" : "Voice error, dobara try karo";
    stopListening();
  });

  recognizer.addEventListener("end", () => {
    if (isListening) {
      // Chrome auto-stops after a pause; restart seamlessly if the
      // learner hasn't clicked stop themselves.
      recognizer.start();
    }
  });

  function startListening() {
    baseText = input.value.trim();
    isListening = true;
    micBtn.textContent = "⏹ Rok do";
    micStatus.textContent = "Sun raha hoon... bolo";
    recognizer.start();
  }

  function stopListening() {
    isListening = false;
    micBtn.textContent = "🎤 Voice se likho";
    micStatus.textContent = "";
    recognizer.stop();
  }

  micBtn.addEventListener("click", () => {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  });
})();
