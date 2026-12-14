(() => {
  const PIPELINE_STEPS = ["perception", "layout", "accessibility", "heuristics", "interaction", "recommendation", "validation"];
  let currentReport = null;
  let activeSeverityFilter = "All";
  let selectedExampleFile = null;

  // ---------- Navigation ----------
  function showView(name) {
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    document.querySelectorAll(".nav-link").forEach(l => l.classList.remove("active"));
    const view = document.getElementById(`view-${name}`);
    if (view) view.classList.add("active");
    const link = document.querySelector(`.nav-link[data-view="${name}"]`);
    if (link) link.classList.add("active");
  }

  document.querySelectorAll(".nav-link").forEach(link => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      showView(link.dataset.view);
    });
  });
  document.querySelectorAll("[data-view-link]").forEach(link => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      showView(link.dataset.viewLink);
    });
  });

  // ---------- Dropzone ----------
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const fileChosen = document.getElementById("file-chosen");

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });
  dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("drag-over"); });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag-over"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("drag-over");
    if (e.dataTransfer.files.length) {
      fileInput.files = e.dataTransfer.files;
      selectedExampleFile = null;
      updateFileChosen();
    }
  });
  fileInput.addEventListener("change", () => { selectedExampleFile = null; updateFileChosen(); });

  function updateFileChosen() {
    if (fileInput.files.length) {
      fileChosen.textContent = `Selected: ${fileInput.files[0].name}`;
      document.querySelectorAll(".example-chip").forEach(c => c.classList.remove("selected"));
    } else {
      fileChosen.textContent = "";
    }
  }

  // ---------- Examples ----------
  async function loadExamples() {
    try {
      const res = await fetch("/api/examples");
      const files = await res.json();
      const list = document.getElementById("examples-list");
      list.innerHTML = "";
      files.forEach(name => {
        const chip = document.createElement("div");
        chip.className = "example-chip";
        chip.textContent = name.replace(/\.[^.]+$/, "").replace(/_/g, " ");
        chip.addEventListener("click", () => {
          document.querySelectorAll(".example-chip").forEach(c => c.classList.remove("selected"));
          chip.classList.add("selected");
          selectedExampleFile = name;
          fileInput.value = "";
          fileChosen.textContent = `Using example: ${name}`;
        });
        list.appendChild(chip);
      });
    } catch (e) { /* backend may not be running yet */ }
  }
  loadExamples();

  // ---------- Pipeline ----------
  function resetPipeline() {
    document.querySelectorAll(".pipeline-steps li").forEach(li => li.classList.remove("running", "done"));
  }

  // ---------- Submit ----------
  const form = document.getElementById("analyze-form");
  const submitBtn = document.getElementById("submit-btn");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const interfaceName = document.getElementById("interface-name").value || "Untitled interface";
    const url = document.getElementById("interface-url").value || "";

    const formData = new FormData();
    formData.append("interface_name", interfaceName);
    formData.append("url", url);

    if (fileInput.files.length) {
      formData.append("file", fileInput.files[0]);
    } else if (selectedExampleFile) {
      const res = await fetch(`/api/examples/${selectedExampleFile}`);
      const blob = await res.blob();
      formData.append("file", blob, selectedExampleFile);
    } else {
      alert("Please choose a screenshot or an example first.");
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = "Running agent pipeline...";
    resetPipeline();

    try {
      const res = await fetch("/api/analyze", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await res.text());
      const report = await res.json();
      currentReport = report;
      document.querySelectorAll(".pipeline-steps li").forEach(li => li.classList.add("done"));
      renderReport(report);
      showView("report");
    } catch (err) {
      alert("Analysis failed: " + err.message);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Run usability evaluation";
    }
  });

  // ---------- Report rendering ----------
  function renderReport(report) {
    document.getElementById("report-empty").hidden = true;
    const content = document.getElementById("report-content");
    content.hidden = false;

    document.getElementById("report-title").textContent = `Usability Report — ${report.interface_name}`;
    document.getElementById("report-meta").textContent =
      `Run ${report.run_id} • ${report.orchestrator} • ${report.duration_sec}s • ${report.elements.length} elements detected`;

    try {
      renderMetrics(report);
    } catch (err) {
      console.error("Quality metrics failed to render:", err);
    }

    const summary = report.summary;
    const grid = document.getElementById("summary-grid");
    grid.innerHTML = `
      ${card(summary.total_issues, "Total issues")}
      ${card(summary.by_severity.High || 0, "High severity")}
      ${card(summary.by_severity.Medium || 0, "Medium severity")}
      ${card(summary.validated_count, "Validated")}
    `;

    const img = document.getElementById("evidence-img");
    img.src = `/api/runs/${report.run_id}/evidence.png?ts=${Date.now()}`;
    document.getElementById("evidence-caption").textContent =
      `Annotated evidence — run ${report.run_id}`;

    renderFilters(report.issues);
    activeSeverityFilter = "All";
    renderIssues(report.issues);

    document.getElementById("download-json").onclick = () => window.open(`/api/runs/${report.run_id}/report.json`, "_blank");
    document.getElementById("download-html").onclick = () => window.open(`/api/runs/${report.run_id}/report.html`, "_blank");
    document.getElementById("download-pdf").onclick = async () => {
      const btn = document.getElementById("download-pdf");
      const label = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Generating PDF…";
      try {
        const res = await fetch(`/api/runs/${report.run_id}/report.pdf`);
        if (!res.ok) {
          const raw = await res.text().catch(() => "");
          let message = raw || `HTTP ${res.status}`;
          try {
            const data = JSON.parse(raw);
            if (data && data.detail) {
              message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
            }
          } catch (e) { /* plain-text error body */ }
          throw new Error(message);
        }
        const blob = await res.blob();
        if (!blob.size) throw new Error("The server returned an empty PDF file.");
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `usability-report-${report.run_id}.pdf`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        // Revoke later: revoking synchronously can cancel the download in some browsers.
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      } catch (err) {
        alert("PDF download failed: " + err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = label;
      }
    };
  }

  function card(num, label) {
    return `<div class="summary-card"><div class="num">${num}</div><div class="label">${label}</div></div>`;
  }

  // ---------- Quality metrics ----------
  const METRIC_STORE_KEY = "ue.metrics.v1";
  const METRIC_BREADTH_TARGET = 6;

  const METRIC_ICONS = {
    validation: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="m9 12 2 2 4-4"/></svg>',
    confidence: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 15.5a9 9 0 1 0-17 0"/><path d="m12 13 4-3"/><circle cx="12" cy="14" r="1"/></svg>',
    linkage: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.07 0l2-2a5 5 0 0 0-7.07-7.07l-1.1 1.1"/><path d="M14 11a5 5 0 0 0-7.07 0l-2 2a5 5 0 0 0 7.07 7.07l1.1-1.1"/></svg>',
    lowrisk: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16l-6.5 7.5V19l-3-1.5v-6z"/></svg>',
    breadth: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>',
    completion: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M8.5 6H14a4 4 0 0 1 4 4v5.5"/></svg>'
  };

  function clampPct(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) return 0;
    return Math.max(0, Math.min(100, n));
  }

  function computeMetrics(report) {
    const issues = Array.isArray(report.issues) ? report.issues : [];
    const total = issues.length;
    const high = issues.filter(i => i.severity === "High").length;
    const validated = issues.filter(i => i.validated).length;
    const linked = issues.filter(i => Array.isArray(i.related_elements) && i.related_elements.length > 0).length;

    const confidenceWeights = { "Confirmed": 100, "Possible issue": 60, "Low confidence": 20 };
    const confidence = total
      ? issues.reduce((sum, i) => sum + (confidenceWeights[i.confidence] ?? 40), 0) / total
      : 0;

    const categories = new Set(issues.map(i => i.category).filter(Boolean));
    const phases = ["perception", "analysis", "interaction", "recommendation", "validation"];
    const logText = (Array.isArray(report.log) ? report.log : []).join("\n").toLowerCase();
    const phasesDone = phases.filter(phase => logText.includes(phase)).length;

    return [
      {
        id: "validation",
        title: "Validation",
        desc: "Findings satisfying the evidence rule.",
        value: clampPct(total ? (validated / total) * 100 : 100)
      },
      {
        id: "confidence",
        title: "Confidence",
        desc: "Average verification strength of findings.",
        value: clampPct(confidence)
      },
      {
        id: "linkage",
        title: "Element Linkage",
        desc: "Findings tied to detected UI elements.",
        value: clampPct(total ? (linked / total) * 100 : 0)
      },
      {
        id: "lowrisk",
        title: "Low-Risk Findings",
        desc: "Findings below high severity.",
        value: clampPct(total ? ((total - high) / total) * 100 : 100)
      },
      {
        id: "breadth",
        title: "Breadth",
        desc: "Usability dimensions covered.",
        value: clampPct(Math.min(100, (categories.size / METRIC_BREADTH_TARGET) * 100))
      },
      {
        id: "completion",
        title: "Completion",
        desc: "Pipeline stages completed.",
        value: clampPct((phasesDone / phases.length) * 100)
      }
    ];
  }

  function statusFor(value) {
    if (value >= 90) return { label: "Excellent", cls: "status-excellent" };
    if (value >= 75) return { label: "Good", cls: "status-good" };
    if (value >= 55) return { label: "Average", cls: "status-average" };
    return { label: "Needs Attention", cls: "status-attention" };
  }

  function loadMetricStore() {
    try {
      return JSON.parse(localStorage.getItem(METRIC_STORE_KEY)) || {};
    } catch (e) {
      return {};
    }
  }

  function saveMetricStore(store) {
    try {
      localStorage.setItem(METRIC_STORE_KEY, JSON.stringify(store));
    } catch (e) { /* storage unavailable */ }
  }

  function deltaFor(previous, id, value) {
    if (!previous || !Number.isFinite(previous[id])) return "";
    const diff = value - previous[id];
    if (diff === 0) return `<span class="metric-delta flat">±0 pts</span>`;
    const cls = diff > 0 ? "up" : "down";
    const sign = diff > 0 ? "+" : "−";
    return `<span class="metric-delta ${cls}">${sign}${Math.abs(diff)} pts vs last run</span>`;
  }

  function renderMetrics(report) {
    const grid = document.getElementById("progress-grid");
    if (!grid) return;

    const metrics = computeMetrics(report);
    const store = loadMetricStore();
    const storeKey = (report.interface_name || "Untitled interface").trim().toLowerCase();
    const previous = store[storeKey] || null;

    grid.innerHTML = metrics.map((metric, idx) => {
      const value = Math.round(metric.value);
      const status = statusFor(value);
      return `
        <article class="metric-card">
          <div class="metric-top">
            <span class="metric-icon" aria-hidden="true">${METRIC_ICONS[metric.id] || ""}</span>
            <span class="metric-title">${metric.title}</span>
          </div>
          <div class="metric-ring">
            <svg viewBox="0 0 120 120" role="img" aria-label="${metric.title}: ${value} percent, ${status.label}">
              <defs>
                <linearGradient id="ringGrad${idx}" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#3B82F6"></stop>
                  <stop offset="100%" stop-color="#22D3EE"></stop>
                </linearGradient>
              </defs>
              <circle class="ring-track" cx="60" cy="60" r="52"></circle>
              <circle class="ring-progress" cx="60" cy="60" r="52" stroke="url(#ringGrad${idx})" transform="rotate(-90 60 60)"></circle>
            </svg>
            <div class="metric-value" aria-hidden="true">
              <span class="metric-pct">0</span><span class="metric-pct-sign">%</span>
            </div>
          </div>
          <p class="metric-desc">${metric.desc}</p>
          <div class="metric-foot">
            <span class="metric-status ${status.cls}">${status.label}</span>
            ${deltaFor(previous, metric.id, value)}
          </div>
        </article>`;
    }).join("");

    store[storeKey] = metrics.reduce((acc, metric) => {
      acc[metric.id] = Math.round(metric.value);
      return acc;
    }, {});
    saveMetricStore(store);

    animateMetricRings(grid, metrics.map(metric => metric.value));
  }

  function animateMetricRings(grid, targets) {
    const cards = Array.from(grid.querySelectorAll(".metric-card"));
    const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduceMotion || !("IntersectionObserver" in window)) {
      cards.forEach((card, idx) => animateRing(card, targets[idx], true));
      return;
    }

    const observer = new IntersectionObserver((entries, obs) => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        const idx = Number(entry.target.dataset.metricIndex);
        animateRing(entry.target, targets[idx], false);
        obs.unobserve(entry.target);
      });
    }, { threshold: 0.25 });

    cards.forEach((card, idx) => {
      card.dataset.metricIndex = idx;
      observer.observe(card);
    });
  }

  function animateRing(card, target, instant) {
    const circle = card.querySelector(".ring-progress");
    const label = card.querySelector(".metric-pct");
    if (!circle || !label) return;

    const radius = circle.r.baseVal.value;
    const circumference = 2 * Math.PI * radius;
    circle.style.strokeDasharray = `${circumference}`;

    function setValue(value) {
      label.textContent = value;
      circle.style.strokeDashoffset = `${circumference * (1 - value / 100)}`;
    }

    if (instant) {
      setValue(Math.round(target));
      return;
    }

    setValue(0);
    const duration = 1000;
    const start = performance.now();

    function tick(now) {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      setValue(Math.round(target * eased));
      if (t < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  function renderFilters(issues) {
    const sevs = ["All", "High", "Medium", "Low"];
    const wrap = document.getElementById("filters");
    wrap.innerHTML = "";
    sevs.forEach(sev => {
      const chip = document.createElement("div");
      chip.className = "filter-chip" + (sev === "All" ? " active" : "");
      chip.innerHTML = sev === "All"
        ? `All <span class="count">${issues.length}</span>`
        : `${sev} <span class="count">${issues.filter(i => i.severity === sev).length}</span>`;
      chip.addEventListener("click", () => {
        document.querySelectorAll(".filter-chip").forEach(c => c.classList.remove("active"));
        chip.classList.add("active");
        activeSeverityFilter = sev;
        renderIssues(issues);
      });
      wrap.appendChild(chip);
    });
  }

  function renderIssues(issues) {
    const list = document.getElementById("issues-list");
    const filtered = activeSeverityFilter === "All" ? issues : issues.filter(i => i.severity === activeSeverityFilter);
    if (!filtered.length) {
      list.innerHTML = `<p style="color:var(--muted)">No issues in this category.</p>`;
      return;
    }
    list.innerHTML = filtered.map(issue => `
      <div class="issue-card sev-${issue.severity}">
        <div class="issue-top">
          <span class="issue-id">${issue.issue_id}</span>
          <span>
            <span class="badge ${issue.severity}">${issue.severity}</span>
            <span class="badge conf">${issue.confidence}</span>
          </span>
        </div>
        <h3>${escapeHtml(issue.claim)}</h3>
        <div class="meta-row">Category: ${issue.category} • Agent: ${issue.agent}${issue.heuristic_ref ? " • " + issue.heuristic_ref : ""}</div>
        <p><strong>Evidence</strong> ${escapeHtml(issue.evidence)}</p>
        <p><strong>Recommendation</strong> ${escapeHtml(issue.recommendation)}</p>
        ${issue.validation_note ? `<p style="color:var(--muted); font-size:0.78rem;"><strong>Validation</strong> ${escapeHtml(issue.validation_note)}</p>` : ""}
      </div>
    `).join("");
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }
})();
