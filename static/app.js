let ROUTING_MAP = {};
let KEYWORD_RULES = [];

const $ = (id) => document.getElementById(id);

function esc(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => t.classList.add("hidden"), 3200);
}

function renderStats(stats) {
  if (!stats) return;
  $("stat-total").textContent = stats.total;
  $("stat-critical").textContent = stats.critical;
  $("stat-open").textContent = stats.open;
  $("stat-progress").textContent = stats.in_progress;
  $("stat-resolved").textContent = stats.resolved;
}

function sevBadge(sev) {
  const cls = { Critical: "sev-crit", High: "sev-high", Medium: "sev-med", Low: "sev-low" }[sev] || "sev-med";
  return `<span class="badge ${cls}">${esc(sev)}</span>`;
}

function statusBadge(st) {
  const cls = { Open: "badge-open", "In Progress": "badge-progress", Resolved: "badge-resolved" }[st] || "badge-open";
  return `<span class="badge ${cls}">${esc(st)}</span>`;
}

function tagsHtml(tags) {
  if (!tags || !tags.length) return "";
  return `<div class="tag-row">${tags.map((t) => `<span class="tag-chip">${esc(t)}</span>`).join("")}</div>`;
}

function stepperHtml(status) {
  const s1 = status === "Open" ? "current" : "done";
  const s2 = status === "In Progress" ? "current" : status === "Resolved" ? "done" : "";
  const s3 = status === "Resolved" ? "done" : "";
  return `
    <div class="stepper">
      <span class="step ${s1}">1. Open</span> &rarr;
      <span class="step ${s2}">2. In Progress</span> &rarr;
      <span class="step ${s3}">3. Resolved</span>
    </div>`;
}

function openLightbox(url) {
  $("lightbox-img").src = url;
  $("lightbox").classList.remove("hidden");
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  if (tabName === "track") loadTrackList();
  if (tabName === "dept") loadDeptTable();
}

function updateRoutePreview() {
  const cat = $("category").value;
  const desc = $("description").value.toLowerCase();
  let info = ROUTING_MAP[cat];
  if (!info) {
    for (const [kws, matchedCat] of KEYWORD_RULES) {
      if (kws.some((k) => desc.includes(k))) {
        info = ROUTING_MAP[matchedCat];
        break;
      }
    }
  }
  const box = $("route-preview");
  if (info) {
    box.innerHTML = `Direct Push Target: <strong>${esc(info[0])}</strong> (${esc(info[1])}) &bull; Target SLA: <strong>${esc(info[2])}</strong>`;
  } else {
    box.innerHTML = `Direct Push Target: <strong>Estate Office (General Desk)</strong> (estate.office@campus.edu) &bull; Target SLA: <strong>24 hours</strong>`;
  }
}

async function initMeta() {
  const res = await fetch("/api/meta");
  const data = await res.json();
  ROUTING_MAP = data.routing;
  KEYWORD_RULES = data.keywords;
  renderStats(data.stats);

  // Populate category select
  const catSel = $("category");
  catSel.innerHTML =
    Object.entries(ROUTING_MAP)
      .map(([cat, info]) => `<option value="${esc(cat)}">${esc(cat)} &rarr; ${esc(info[0])}</option>`)
      .join("") +
    `<option value="Other / Auto-Detect">Other (Auto-Detect Department from Description)</option>`;

  // Populate department filter
  const uniqueDepts = Array.from(new Set(Object.values(ROUTING_MAP).map((v) => v[0]))).sort();
  uniqueDepts.push("Estate Office (General Desk)");
  $("filter-dept").innerHTML =
    `<option value="All">All Departments</option>` +
    uniqueDepts.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("");

  // Populate department directory cards
  $("dept-directory").innerHTML = Object.entries(ROUTING_MAP)
    .map(
      ([cat, info]) => `
      <button type="button" class="dept-card" onclick="jumpToDept('${esc(info[0])}')">
        <strong>${esc(info[0])}</strong>
        <span>${esc(cat)} &bull; SLA: ${esc(info[2])}</span>
      </button>`
    )
    .join("");

  updateRoutePreview();
}

window.jumpToDept = function (deptName) {
  $("filter-dept").value = deptName;
  $("filter-sev").value = "All";
  $("filter-status").value = "All";
  switchTab("dept");
};

async function loadTrackList() {
  const q = $("track-search").value.trim();
  const res = await fetch(`/api/complaints?q=${encodeURIComponent(q)}`);
  const data = await res.json();
  renderStats(data.stats);

  const box = $("track-list");
  if (!data.complaints.length) {
    box.innerHTML = `<p class="muted">No complaints found matching your search.</p>`;
    return;
  }

  box.innerHTML = data.complaints
    .map(
      (c) => `
      <div class="ticket-card">
        <div>
          <div class="ticket-meta">
            <span class="ticket-id">${esc(c.ticket_id)}</span>
            ${sevBadge(c.severity)}
            ${statusBadge(c.status)}
            <span class="muted">${esc(c.created_at)}</span>
          </div>
          <div class="ticket-loc">${esc(c.location)} &mdash; <span class="muted">${esc(c.category)}</span></div>
          <div class="ticket-desc">${esc(c.description)}</div>
          ${tagsHtml(c.impact_tags)}
          ${stepperHtml(c.status)}
          <div class="ticket-remarks"><strong>${esc(c.department)}:</strong> ${esc(c.dept_remarks)}</div>
        </div>
        <div>
          ${
            c.image_url
              ? `<img src="${esc(c.image_url)}" class="thumb" alt="Fault photo" onclick="openLightbox('${esc(c.image_url)}')">`
              : `<span class="muted">No photo</span>`
          }
        </div>
      </div>`
    )
    .join("");
}

async function loadDeptTable() {
  const dept = $("filter-dept").value;
  const sev = $("filter-sev").value;
  const status = $("filter-status").value;

  const params = new URLSearchParams({ dept, severity: sev, status });
  $("export-csv-btn").href = `/api/export.csv?${params.toString()}`;

  const res = await fetch(`/api/complaints?${params.toString()}`);
  const data = await res.json();
  renderStats(data.stats);

  const tbody = $("dept-tbody");
  if (!data.complaints.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="muted">No complaints in this filtered queue.</td></tr>`;
    return;
  }

  tbody.innerHTML = data.complaints
    .map(
      (c) => `
      <tr>
        <td><strong>${esc(c.ticket_id)}</strong><br>${sevBadge(c.severity)}</td>
        <td>
          <strong>${esc(c.location)}</strong><br>
          ${esc(c.description)}
          ${tagsHtml(c.impact_tags)}
          <div class="muted" style="margin-top:4px;">By: ${esc(c.reporter_name)} (${esc(c.reporter_role)})</div>
        </td>
        <td>
          ${
            c.image_url
              ? `<img src="${esc(c.image_url)}" class="thumb" alt="Photo" onclick="openLightbox('${esc(c.image_url)}')">`
              : `<span class="muted">No photo</span>`
          }
        </td>
        <td><strong>${esc(c.department)}</strong><br><span class="muted">SLA: ${esc(c.sla)}</span></td>
        <td>${statusBadge(c.status)}<br><span class="muted">${esc(c.updated_at)}</span></td>
        <td>
          <div class="action-stack">
            <select id="st-${esc(c.ticket_id)}">
              <option value="Open" ${c.status === "Open" ? "selected" : ""}>Open</option>
              <option value="In Progress" ${c.status === "In Progress" ? "selected" : ""}>In Progress</option>
              <option value="Resolved" ${c.status === "Resolved" ? "selected" : ""}>Resolved</option>
            </select>
            <input id="rm-${esc(c.ticket_id)}" type="text" value="${esc(c.dept_remarks)}" placeholder="Action note...">
            <div class="action-row">
              <button type="button" class="btn-primary btn-sm" onclick="saveTicket('${esc(c.ticket_id)}')">Save</button>
              <button type="button" class="btn-danger" onclick="removeTicket('${esc(c.ticket_id)}')">Delete</button>
            </div>
          </div>
        </td>
      </tr>`
    )
    .join("");
}

window.saveTicket = async function (ticketId) {
  const status = $(`st-${ticketId}`).value;
  const dept_remarks = $(`rm-${ticketId}`).value;
  const res = await fetch(`/api/complaints/${encodeURIComponent(ticketId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status, dept_remarks }),
  });
  if (res.ok) {
    showToast(`Updated ${ticketId} to ${status}`);
    loadDeptTable();
  }
};

window.removeTicket = async function (ticketId) {
  if (!confirm(`Delete ticket ${ticketId}?`)) return;
  const res = await fetch(`/api/complaints/${encodeURIComponent(ticketId)}`, { method: "DELETE" });
  if (res.ok) {
    showToast(`Deleted ${ticketId}`);
    loadDeptTable();
  }
};

document.addEventListener("DOMContentLoaded", () => {
  initMeta();

  document.querySelectorAll(".tab-btn").forEach((btn) =>
    btn.addEventListener("click", () => switchTab(btn.dataset.tab))
  );

  $("category").addEventListener("change", updateRoutePreview);
  $("description").addEventListener("input", (e) => {
    $("char-count").textContent = `${e.target.value.length} / 500 characters`;
    updateRoutePreview();
  });

  // Photo drag & preview
  const dropZone = $("drop-zone");
  const photoInput = $("photo-input");
  const previewFile = (file) => {
    if (!file) {
      $("photo-name").textContent = "No file selected";
      $("photo-preview").classList.add("hidden");
      return;
    }
    $("photo-name").textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    const reader = new FileReader();
    reader.onload = (ev) => {
      $("photo-preview").src = ev.target.result;
      $("photo-preview").classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  };
  photoInput.addEventListener("change", () => previewFile(photoInput.files[0]));
  dropZone.addEventListener("dragover", (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files.length) {
      photoInput.files = e.dataTransfer.files;
      previewFile(e.dataTransfer.files[0]);
    }
  });

  // Submit complaint via Fetch API
  $("report-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("submit-btn");
    btn.disabled = true;
    btn.textContent = "Submitting...";
    const banner = $("submit-banner");
    banner.classList.add("hidden");

    try {
      const formData = new FormData(e.target);
      const res = await fetch("/api/complaints", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        banner.className = "banner error";
        banner.textContent = data.error || "Failed to submit complaint.";
        banner.classList.remove("hidden");
      } else {
        const c = data.complaint;
        renderStats(data.stats);
        banner.className = "banner";
        banner.innerHTML = `<strong>Complaint Submitted!</strong> Ticket <strong>${esc(c.ticket_id)}</strong> (${esc(c.severity)}) pushed directly to <strong>${esc(c.department)}</strong> (${esc(c.dept_email)}) &bull; SLA: ${esc(c.sla)}.`;
        banner.classList.remove("hidden");
        e.target.reset();
        $("char-count").textContent = "0 / 500 characters";
        previewFile(null);
        updateRoutePreview();
        showToast(`Ticket ${c.ticket_id} dispatched!`);
      }
    } catch {
      banner.className = "banner error";
      banner.textContent = "Network error while submitting complaint.";
      banner.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Submit & Push Directly to Department";
    }
  });

  // Search & filters
  $("track-search").addEventListener("input", loadTrackList);
  $("track-clear").addEventListener("click", () => { $("track-search").value = ""; loadTrackList(); });
  ["filter-dept", "filter-sev", "filter-status"].forEach((id) => $(id).addEventListener("change", loadDeptTable));
  $("dept-reset").addEventListener("click", () => {
    $("filter-dept").value = "All";
    $("filter-sev").value = "All";
    $("filter-status").value = "All";
    loadDeptTable();
  });

  $("lightbox").addEventListener("click", () => $("lightbox").classList.add("hidden"));
});
