const $ = (s) => document.querySelector(s);
const state = { page: 1, pages: 1 };
const esc = (s) => Object.assign(document.createElement("div"), { textContent: s }).innerHTML;

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" }, ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

const debounce = (fn, ms = 300) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

async function loadJobs() {
  const p = new URLSearchParams({ q: $("#q").value, type: $("#type").value, page: state.page });
  const d = await api(`/api/jobs?${p}`);
  state.pages = Math.max(d.pages, 1);
  $("#jobs").innerHTML = d.jobs.length ? d.jobs.map((j) => `
    <div class="job"><div><a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a>
      <small>${esc(j.company)} · <span class="tag">${esc(j.type)}</span></small></div>
      <select data-id="${j.id}">
        <option value="">Track…</option>
        ${STATUSES.map((s) => `<option ${j.status === s ? "selected" : ""}>${s}</option>`).join("")}
      </select></div>`).join("") : "<p>No openings found.</p>";
  $("#pageinfo").textContent = `Page ${state.page} / ${state.pages} (${d.total})`;
  $("#prev").disabled = state.page <= 1;
  $("#next").disabled = state.page >= state.pages;
}

async function loadTracker() {
  const [board, stats] = await Promise.all([api("/api/tracker"), api("/api/stats")]);
  $("#board").innerHTML = STATUSES.map((s) => `<div class="col"><h3>${s} (${board[s].length})</h3>
    ${board[s].map((j) => `<div class="card">${esc(j.title)} – ${esc(j.company)}</div>`).join("")}</div>`).join("");
  $("#rate").textContent = stats.interview_rate + "%";
  drawChart(stats.counts);
}

function drawChart(counts) {
  const c = $("#chart"), x = c.getContext("2d");
  const vals = STATUSES.map((s) => counts[s]), max = Math.max(...vals, 1);
  const css = getComputedStyle(document.documentElement);
  x.clearRect(0, 0, c.width, c.height);
  const w = c.width / STATUSES.length;
  vals.forEach((v, i) => {
    const h = (v / max) * (c.height - 40);
    x.fillStyle = css.getPropertyValue("--accent");
    x.fillRect(i * w + 10, c.height - 25 - h, w - 20, h);
    x.fillStyle = css.getPropertyValue("--text");
    x.font = "11px system-ui"; x.textAlign = "center";
    x.fillText(STATUSES[i], i * w + w / 2, c.height - 8);
    x.fillText(v, i * w + w / 2, c.height - 30 - h);
  });
}

$("#q").addEventListener("input", debounce(() => { state.page = 1; loadJobs(); }));
$("#type").addEventListener("change", () => { state.page = 1; loadJobs(); });
$("#prev").onclick = () => { state.page--; loadJobs(); };
$("#next").onclick = () => { state.page++; loadJobs(); };
$("#jobs").addEventListener("change", async (e) => {
  if (!e.target.matches("select")) return;
  await api(`/api/jobs/${e.target.dataset.id}/status`, { method: "PATCH", body: { status: e.target.value || null } });
  loadTracker();
});
$("#add").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = $("#msg");
  try {
    await api("/api/jobs", { method: "POST", body: Object.fromEntries(new FormData(e.target)) });
    e.target.reset(); msg.textContent = "Shared ✔"; state.page = 1; loadJobs();
  } catch (err) { msg.textContent = err.message; }
});
$("#theme").onclick = () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "" : "dark";
  loadTracker();
};

loadJobs(); loadTracker();
