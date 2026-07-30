/*
 * main.js
 * -------
 * Shared utilities loaded on every page:
 *   - api(): a thin fetch() wrapper that attaches the auth token,
 *     parses JSON, and throws a readable error on failure
 *   - auth helpers: read/write the logged-in user + token from
 *     localStorage, and render the correct nav links
 *   - theme toggle: persists light/dark choice across visits
 *   - toast(): small transient notification in the bottom-right
 *
 * Every other page-specific script (dashboard.js, practice.js, ...)
 * assumes this file has already run.
 */

const ENGROZ_TOKEN_KEY = "engroz_token";
const ENGROZ_USER_KEY = "engroz_user";

function getToken() {
  return localStorage.getItem(ENGROZ_TOKEN_KEY);
}

function getStoredUser() {
  const raw = localStorage.getItem(ENGROZ_USER_KEY);
  return raw ? JSON.parse(raw) : null;
}

function setSession(token, user) {
  localStorage.setItem(ENGROZ_TOKEN_KEY, token);
  localStorage.setItem(ENGROZ_USER_KEY, JSON.stringify(user));
}

function clearSession() {
  localStorage.removeItem(ENGROZ_TOKEN_KEY);
  localStorage.removeItem(ENGROZ_USER_KEY);
}

function isLoggedIn() {
  return !!getToken();
}

async function api(path, options = {}) {
  const headers = options.headers ? { ...options.headers } : {};
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(path, { ...options, headers });

  if (response.status === 204) {
    return null;
  }

  const isJson = (response.headers.get("content-type") || "").includes("application/json");
  const data = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    const message = isJson && data && data.detail ? data.detail : "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return data;
}

function toast(message, isError = false) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = message;
  el.style.background = isError ? "var(--danger)" : "var(--ink)";
  el.classList.add("show");
  clearTimeout(window.__engrozToastTimer);
  window.__engrozToastTimer = setTimeout(() => el.classList.remove("show"), 3200);
}

function requireAuthOrRedirect() {
  if (!isLoggedIn()) {
    window.location.href = "/login";
  }
}

function renderNavAuthArea() {
  const area = document.getElementById("navAuthArea");
  if (!area) return;

  if (isLoggedIn()) {
    const user = getStoredUser();
    area.innerHTML = `
      <span class="mono" style="font-size:0.85rem;color:var(--ink-soft);margin-right:4px;">${user ? user.full_name.split(" ")[0] : ""}</span>
      <a href="#" id="logoutLink">Logout</a>
    `;
    document.getElementById("logoutLink").addEventListener("click", (e) => {
      e.preventDefault();
      clearSession();
      window.location.href = "/";
    });
  } else {
    area.innerHTML = `<a href="/login">Login</a> <a href="/register">Sign up</a>`;
  }
}

function initThemeToggle() {
  const stored = localStorage.getItem("engroz_theme");
  const initial = stored || "dark";
  document.documentElement.setAttribute("data-theme", initial);

  const btn = document.getElementById("themeToggle");
  if (!btn) return;
  btn.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("engroz_theme", next);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  renderNavAuthArea();
});
