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

  // ---------- Pipeline animation ----------
  function resetPipeline() {
    document.querySelectorAll(".pipeline-steps li").forEach(li => li.classList.remove("running", "done"));
  }
  function animatePipeline() {
    resetPipeline();
    let i = 0;
    const items = document.querySelectorAll(".pipeline-steps li");
    const interval = setInterval(() => {
      if (i > 0) items[i - 1].classList.replace("running", "done");
      if (i < items.length) {
        items[i].classList.add("running");
        i++;
      } else {
        clearInterval(interval);
      }
    }, 450);
    return interval;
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
    const anim = animatePipeline();

    try {
      const res = await fetch("/api/analyze", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await res.text());
      const report = await res.json();
      currentReport = report;
      clearInterval(anim);
      document.querySelectorAll(".pipeline-steps li").forEach(li => li.classList.add("done"));
      renderReport(report);
      setTimeout(() => showView("report"), 500);
    } catch (err) {
      clearInterval(anim);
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

    const summary = report.summary;
    const grid = document.getElementById("summary-grid");
    grid.innerHTML = `
      ${card(summary.total_issues, "Total issues")}
      ${card(summary.by_severity.High || 0, "High severity")}
      ${card(summary.by_severity.Medium || 0, "Medium severity")}
      ${card(summary.validated_count, "Validated")}
    `;
    animateCounters(grid);

    const img = document.getElementById("evidence-img");
    img.src = `/api/runs/${report.run_id}/evidence.png?ts=${Date.now()}`;
    document.getElementById("evidence-caption").textContent =
      `Annotated evidence — run ${report.run_id}`;

    renderFilters(report.issues);
    activeSeverityFilter = "All";
    renderIssues(report.issues);

    document.getElementById("download-json").onclick = () => window.open(`/api/runs/${report.run_id}/report.json`, "_blank");
    document.getElementById("download-html").onclick = () => window.open(`/api/runs/${report.run_id}/report.html`, "_blank");
  }

  function card(num, label) {
    return `<div class="summary-card"><div class="num" data-count="${num}">0</div><div class="label">${label}</div></div>`;
  }

  function animateCounters(scope) {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    scope.querySelectorAll(".num[data-count]").forEach(el => {
      const target = Number(el.dataset.count) || 0;
      if (reduce || !target) { el.textContent = target; return; }
      const duration = 650;
      const start = performance.now();
      function tick(now) {
        const t = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - t, 3);
        el.textContent = Math.round(target * eased);
        if (t < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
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
    list.innerHTML = filtered.map((issue, idx) => `
      <div class="issue-card sev-${issue.severity}" style="--i:${idx}">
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
