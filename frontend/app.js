const API = (window.API_BASE || "") + "/api";
const list = document.getElementById("task-list");
const form = document.getElementById("task-form");
const input = document.getElementById("task-input");
const status = document.getElementById("status");

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.status === 204 ? null : res.json();
}

async function load() {
  try {
    const tasks = await api("/tasks");
    list.innerHTML = "";
    for (const t of tasks) {
      const li = document.createElement("li");
      if (t.done) li.classList.add("done");
      const span = document.createElement("span");
      span.textContent = t.title;
      span.onclick = async () => { await api(`/tasks/${t.id}`, { method: "PATCH" }); load(); };
      const del = document.createElement("button");
      del.textContent = "Delete";
      del.onclick = async () => { await api(`/tasks/${t.id}`, { method: "DELETE" }); load(); };
      li.append(span, del);
      list.append(li);
    }
    const h = await api("/health");
    status.textContent = `Backend: ${h.status} · Database: ${h.database} · ${tasks.length} task(s)`;
  } catch (e) {
    status.textContent = "Cannot reach backend: " + e.message;
  }
}

form.onsubmit = async (e) => {
  e.preventDefault();
  const title = input.value.trim();
  if (!title) return;
  await api("/tasks", { method: "POST", body: JSON.stringify({ title }) });
  input.value = "";
  load();
};

load();
