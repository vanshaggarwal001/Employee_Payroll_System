/* PayrollPro front-end behaviour (no inline scripts, so CSP stays strict). */
(function () {
  "use strict";

  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  /* Confirmation dialog for any <form data-confirm="..."> */
  const modalElement = document.getElementById("confirmModal");
  let pending = null;
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.dataset.confirm || form.dataset.confirmed === "1") return;
    event.preventDefault();
    pending = { form, submitter: event.submitter };
    document.getElementById("confirmMessage").textContent = form.dataset.confirm;
    bootstrap.Modal.getOrCreateInstance(modalElement).show();
  });
  document.getElementById("confirmOk").addEventListener("click", () => {
    if (!pending) return;
    const { form, submitter } = pending;
    pending = null;
    bootstrap.Modal.getInstance(modalElement).hide();
    form.dataset.confirmed = "1";
    form.requestSubmit(submitter || undefined);
  });

  /* Success notifications fade away */
  $$(".alert.auto-dismiss").forEach((alert) => {
    setTimeout(() => bootstrap.Alert.getOrCreateInstance(alert).close(), 6000);
  });

  /* Show / hide password */
  $$("[data-toggle-password]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.togglePassword);
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.querySelector("i").className = show ? "bi bi-eye-slash" : "bi bi-eye";
    });
  });

  /* Click a column heading to sort the rows on screen */
  $$("table.sortable").forEach((table) => {
    const headers = $$("thead th", table);
    headers.forEach((header, index) => {
      if (header.classList.contains("no-sort")) return;
      header.addEventListener("click", () => {
        const ascending = header.getAttribute("aria-sort") !== "ascending";
        headers.forEach((h) => h.removeAttribute("aria-sort"));
        header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
        const value = (row) => {
          const cell = row.cells[index];
          return (cell.dataset.value ?? cell.textContent).trim();
        };
        const body = table.tBodies[0];
        Array.from(body.rows)
          .sort((a, b) => value(a).localeCompare(value(b), undefined, { numeric: true }) * (ascending ? 1 : -1))
          .forEach((row) => body.appendChild(row));
      });
    });
  });

  /* Instant search inside a table */
  $$("[data-table-filter]").forEach((input) => {
    input.addEventListener("input", () => {
      const term = input.value.trim().toLowerCase();
      $$(input.dataset.tableFilter + " tbody tr").forEach((row) => {
        row.hidden = !row.textContent.toLowerCase().includes(term);
      });
    });
  });

  /* Attendance: mark all visible rows at once */
  $$("[data-mark-all]").forEach((button) => {
    button.addEventListener("click", () => {
      $$(".att-choice input[type=radio]").forEach((radio) => {
        if (!radio.disabled && !radio.closest("tr").hidden && radio.value === button.dataset.markAll) {
          radio.checked = true;
        }
      });
    });
  });

  /* Payroll generation: live net salary preview */
  const generateTable = document.getElementById("generate-table");
  if (generateTable) {
    const total = document.getElementById("net-total");
    const format = (value) => total.dataset.currency +
      value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const recalculate = () => {
      let sum = 0;
      $$("tbody tr[data-gross]", generateTable).forEach((row) => {
        const bonus = parseFloat(row.querySelector(".bonus").value) || 0;
        const other = parseFloat(row.querySelector(".other").value) || 0;
        const gross = parseFloat(row.dataset.gross) + bonus;
        const deductions = parseFloat(row.dataset.deductions) + other;
        row.querySelector(".cell-gross").textContent = format(gross);
        row.querySelector(".cell-deductions").textContent = format(deductions);
        row.querySelector(".cell-net").textContent = format(gross - deductions);
        row.querySelector(".cell-net").classList.toggle("text-danger", gross < deductions);
        if (row.querySelector(".row-check").checked) sum += gross - deductions;
      });
      total.textContent = format(sum);
    };
    const checkAll = generateTable.querySelector("[data-check-all]");
    checkAll.addEventListener("change", () => {
      $$(".row-check", generateTable).forEach((box) => { box.checked = checkAll.checked; });
      recalculate();
    });
    generateTable.addEventListener("input", recalculate);
    generateTable.addEventListener("change", recalculate);
    recalculate();
  }

  /* Charts: <canvas data-chart="bar|hbar|doughnut" data-source="id-of-json"> */
  if (window.Chart) {
    Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
    Chart.defaults.color = "#64748b";
    $$("canvas[data-chart]").forEach((canvas) => {
      const data = JSON.parse(document.getElementById(canvas.dataset.source).textContent);
      const kind = canvas.dataset.chart;
      const doughnut = kind === "doughnut";
      const rupees = (v) => "₹" + Number(v).toLocaleString("en-IN");
      const valueAxis = {
        beginAtZero: true,
        ticks: canvas.dataset.money ? { callback: rupees } : { precision: 0 },
      };
      const categoryAxis = { grid: { display: false } };
      new Chart(canvas, {
        type: doughnut ? "doughnut" : "bar",
        data: {
          labels: data.labels,
          datasets: [{
            label: canvas.dataset.label || "",
            data: data.values,
            backgroundColor: doughnut ? canvas.dataset.colors.split(",") : "#3b6fe0",
            borderRadius: doughnut ? 0 : 6,
            maxBarThickness: 46,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          indexAxis: kind === "hbar" ? "y" : "x",
          cutout: doughnut ? "68%" : undefined,
          plugins: {
            legend: { display: false },
            tooltip: canvas.dataset.money
              ? { callbacks: { label: (ctx) => rupees(ctx.parsed.y) } } : {},
          },
          scales: doughnut ? {} : kind === "hbar"
            ? { x: valueAxis, y: categoryAxis } : { x: categoryAxis, y: valueAxis },
        },
      });
    });
  }
})();
