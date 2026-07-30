/*
 * pronunciation.js
 * ----------------
 * Two free, browser-native Web APIs power this page:
 *   - SpeechSynthesis (TTS): plays the correct English pronunciation
 *   - SpeechRecognition (STT): listens to what the learner says back
 *
 * The "score" reuses the same word-diff endpoint that translate
 * practice uses — the learner's spoken transcript is compared
 * against the official English text word-by-word, which doubles as
 * a rough pronunciation/recall check (if Chrome couldn't understand
 * a mispronounced word, it usually shows up as a mismatch here too).
 */

requireAuthOrRedirect();

const PARAGRAPH_ID = Number(window.location.pathname.split("/").pop());
document.getElementById("backLink").href = `/paragraphs/${PARAGRAPH_ID}`;

let targetText = "";

async function loadTarget() {
  try {
    const p = await api(`/api/paragraphs/${PARAGRAPH_ID}`);
    targetText = p.english_text.trim();
    document.getElementById("targetText").textContent = targetText;
  } catch (err) {
    toast(err.message, true);
  }
}

document.getElementById("listenBtn").addEventListener("click", () => {
  if (!window.speechSynthesis) {
    toast("Is browser mein text-to-speech support nahi hai", true);
    return;
  }
  const utterance = new SpeechSynthesisUtterance(targetText);
  utterance.lang = "en-US";
  utterance.rate = 0.9;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
});

// ---------- Speech recognition (speak it back) ----------
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const speakBtn = document.getElementById("speakBtn");
const speakStatus = document.getElementById("speakStatus");

if (!SpeechRecognition) {
  speakBtn.style.display = "none";
} else {
  const recognizer = new SpeechRecognition();
  recognizer.lang = "en-US";
  recognizer.interimResults = false;

  let isListening = false;

  recognizer.addEventListener("result", async (event) => {
    const transcript = event.results[0][0].transcript;
    speakStatus.textContent = "Checking...";
    await scoreAttempt(transcript);
  });

  recognizer.addEventListener("error", (event) => {
    speakStatus.textContent = event.error === "not-allowed" ? "Microphone access denied" : "Voice error, dobara try karo";
    resetButton();
  });

  recognizer.addEventListener("end", () => {
    resetButton();
  });

  function resetButton() {
    isListening = false;
    speakBtn.textContent = "🎤 Ab bolo";
  }

  speakBtn.addEventListener("click", () => {
    if (isListening) {
      recognizer.stop();
      return;
    }
    isListening = true;
    speakBtn.textContent = "⏹ Sun raha hoon...";
    speakStatus.textContent = "";
    recognizer.start();
  });
}

async function scoreAttempt(transcript) {
  try {
    const result = await api(`/api/paragraphs/${PARAGRAPH_ID}/check-translation`, {
      method: "POST",
      body: JSON.stringify({ user_translation: transcript }),
    });

    document.getElementById("resultCard").style.display = "block";
    document.getElementById("matchScore").textContent = `${result.accuracy_percent}%`;
    document.getElementById("heardText").textContent = transcript;
    speakStatus.textContent = "";

    await api("/api/progress/log", {
      method: "POST",
      body: JSON.stringify({
        paragraph_id: PARAGRAPH_ID,
        mode: "pronunciation",
        accuracy_percent: result.accuracy_percent,
        minutes_spent: 1,
      }),
    });
  } catch (err) {
    toast(err.message, true);
  }
}

loadTarget();
