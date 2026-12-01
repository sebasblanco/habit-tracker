const listEl = document.getElementById("item-list");
const emptyEl = document.getElementById("empty-state");
const form = document.getElementById("add-form");
const input = document.getElementById("add-input");

function todayISO() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function isoDaysAgo(n) {
  const d = new Date();
  d.setDate(d.getDate() - n);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

async function loadItems() {
  const res = await fetch("/api/items");
  const items = await res.json();
  render(items);
}

function buildHeatmap(createdDate, checkedSet) {
  const WINDOW = 84; // 12 weeks x 7 days — column count must match styles.css .heatmap grid-template-columns
  const cells = [];
  for (let i = WINDOW - 1; i >= 0; i--) {
    const d = isoDaysAgo(i);
    let cls = "cell";
    if (d < createdDate) {
      cls += " future";
    } else if (checkedSet.has(d)) {
      cls += " checked";
    }
    cells.push(`<div class="${cls}" title="${d}"></div>`);
  }
  return cells.join("");
}

async function render(items) {
  listEl.innerHTML = "";
  emptyEl.hidden = items.length > 0;

  for (const item of items) {
    const li = document.createElement("li");
    li.className = "item-card";
    li.innerHTML = `
      <div class="item-top">
        <div class="item-name-block">
          <p class="item-name"></p>
          <p class="item-meta">${item.checked_days} of ${item.days_on_list} days</p>
        </div>
        <div class="item-stat">
          <span class="value">${item.percentage}</span>
          <span class="unit">%</span>
        </div>
      </div>
      <div class="item-actions">
        <button class="toggle-btn ${item.checked_today ? "done" : ""}" data-id="${item.id}">
          ${item.checked_today ? "Done today ✓" : "Mark done today"}
        </button>
        <button class="delete-btn" data-id="${item.id}" title="Delete">Delete</button>
      </div>
      <div class="heatmap-wrap">
        <div class="heatmap" data-heatmap="${item.id}"></div>
        <p class="heatmap-caption">Last 12 weeks</p>
      </div>
    `;
    li.querySelector(".item-name").textContent = item.name;
    listEl.appendChild(li);

    fetch(`/api/items/${item.id}/history`)
      .then((r) => r.json())
      .then((dates) => {
        const set = new Set(dates);
        const target = li.querySelector(`[data-heatmap="${item.id}"]`);
        target.innerHTML = buildHeatmap(item.created_date, set);
      });
  }

  listEl.querySelectorAll(".toggle-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      const res = await fetch(`/api/items/${id}/toggle`, { method: "POST" });
      render(await res.json());
    });
  });

  listEl.querySelectorAll(".delete-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      if (!confirm("Delete this goal and its history? This can't be undone.")) return;
      const res = await fetch(`/api/items/${id}`, { method: "DELETE" });
      render(await res.json());
    });
  });
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = input.value.trim();
  if (!name) return;
  const res = await fetch("/api/items", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  input.value = "";
  render(await res.json());
});

fetch("/api/me")
  .then((r) => r.json())
  .then((me) => {
    document.getElementById("user-username").textContent = me.username;
  });

loadItems();
