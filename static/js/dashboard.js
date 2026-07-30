/*
 * dashboard.js
 * ------------
 * Pulls /api/progress/dashboard and renders it: six stat cards, a
 * hand-drawn SVG bar chart of the last 7 days of practice minutes
 * (no charting library dependency — keeps the page fast and the
 * bundle tiny), and the badge list. Also wires the "Export report"
 * button, which needs an authenticated fetch (not a plain link)
 * because the endpoint requires the bearer token.
 */

requireAuthOrRedirect();

const DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function renderGreeting() {
  const user = getStoredUser();
  const greeting = document.getElementById("greeting");
  if (user) {
    greeting.textContent = `Welcome back, ${user.full_name.split(" ")[0]}`;
  }
}

function renderStats(stats) {
  document.getElementById("statMinutes").textContent = stats.total_minutes;
  document.getElementById("statParagraphs").textContent = stats.total_paragraphs_completed;
  document.getElementById("statWords").textContent = stats.total_words_learned;
  document.getElementById("statAccuracy").textContent =
    stats.average_typing_accuracy !== null && stats.average_typing_accuracy !== undefined
      ? `${stats.average_typing_accuracy}%`
      : "—";
  document.getElementById("statStreak").textContent = `${stats.streak.current_streak_days}d`;
  document.getElementById("statBestStreak").textContent = `${stats.streak.best_streak_days}d`;

  const streakLine = document.getElementById("streakLine");
  const practicedToday = stats.streak.last_practiced_on
    ? new Date(stats.streak.last_practiced_on).toDateString() === new Date().toDateString()
    : false;

  if (stats.streak.minutes_owed > 0) {
    streakLine.textContent = `Kal ${stats.streak.minutes_owed} extra minutes practice karni hogi — ek din miss hua tha.`;
  } else if (!practicedToday && stats.streak.current_streak_days > 0) {
    streakLine.innerHTML = `⏰ Aaj abhi tak practice nahi ki — <strong>${stats.streak.current_streak_days} din ki streak</strong> ko zinda rakhne ke liye aaj bhi karo.`;
  } else if (stats.streak.current_streak_days > 0) {
    streakLine.textContent = `${stats.streak.current_streak_days} din se lagataar practice — is tarah jari rakho!`;
  } else {
    streakLine.textContent = "Aaj se apni streak shuru karo.";
  }
}

function renderWeeklyChart(minutes) {
  const svg = document.getElementById("weeklyChart");
  const width = 560;
  const height = 220;
  const padding = 34;
  const chartWidth = width - padding * 2;
  const chartHeight = height - padding * 2;
  const maxValue = Math.max(...minutes, 10);
  const barWidth = chartWidth / minutes.length - 16;

  const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim() || "#e0982f";
  const inkSoft = getComputedStyle(document.documentElement).getPropertyValue("--ink-soft").trim() || "#4b5468";
  const line = getComputedStyle(document.documentElement).getPropertyValue("--line").trim() || "#d7dbcd";

  let bars = "";
  minutes.forEach((value, i) => {
    const barHeight = (value / maxValue) * chartHeight;
    const x = padding + i * (chartWidth / minutes.length) + 8;
    const y = padding + chartHeight - barHeight;
    bars += `<rect x="${x}" y="${y}" width="${barWidth}" height="${Math.max(barHeight, 2)}" rx="4" fill="${accent}"></rect>`;
    bars += `<text x="${x + barWidth / 2}" y="${padding + chartHeight + 18}" font-size="11" fill="${inkSoft}" text-anchor="middle" font-family="var(--font-mono)">${DAY_LABELS[i]}</text>`;
    bars += `<text x="${x + barWidth / 2}" y="${y - 6}" font-size="11" fill="${inkSoft}" text-anchor="middle">${value}</text>`;
  });

  svg.innerHTML = `
    <line x1="${padding}" y1="${padding + chartHeight}" x2="${width - padding}" y2="${padding + chartHeight}" stroke="${line}" stroke-width="1"></line>
    ${bars}
  `;
}

function renderBadges(badges) {
  const container = document.getElementById("badgesList");
  container.innerHTML = badges
    .map(
      (b) => `
      <div class="badge-row ${b.earned ? "earned" : ""}">
        <span class="icon">${b.icon}</span>
        <div>
          <div class="title">${b.title}</div>
          <div class="desc">${b.description}</div>
        </div>
      </div>`
    )
    .join("");
}

async function loadDashboard() {
  try {
    const stats = await api("/api/progress/dashboard");
    renderStats(stats);
    renderWeeklyChart(stats.weekly_minutes);
    renderBadges(stats.badges);
  } catch (err) {
    toast(err.message, true);
  }
}

document.getElementById("exportBtn").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/progress/export", {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!response.ok) throw new Error("Could not generate report");
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "engroz_progress_report.txt";
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    toast(err.message, true);
  }
});

renderGreeting();
loadDashboard();
