/* Enterprise Platform - progressive enhancement only (no build step needed). */
(function () {
  "use strict";

  /** Reveal elements as they enter the viewport. */
  function initReveal() {
    var nodes = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) {
      nodes.forEach(function (n) { n.classList.add("is-visible"); });
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry, index) {
        if (!entry.isIntersecting) return;
        setTimeout(function () { entry.target.classList.add("is-visible"); }, index * 60);
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.12 });
    nodes.forEach(function (n) { observer.observe(n); });
  }

  /** Animate numeric counters once visible. */
  function initCounters() {
    document.querySelectorAll("[data-count-to]").forEach(function (el) {
      var target = parseFloat(String(el.dataset.countTo).replace(/[^0-9.\-]/g, ""));
      if (isNaN(target)) return;
      var decimals = (String(el.dataset.countTo).split(".")[1] || "").length;
      var start = null;
      var duration = 1100;
      function step(ts) {
        if (start === null) start = ts;
        var progress = Math.min((ts - start) / duration, 1);
        var eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = (target * eased).toLocaleString(undefined, {
          minimumFractionDigits: decimals, maximumFractionDigits: decimals
        });
        if (progress < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }

  /** Dashboard revenue/orders chart. */
  window.renderKpiChart = function (rows) {
    var canvas = document.getElementById("kpiChart");
    if (!canvas || typeof Chart === "undefined" || !rows || !rows.length) return;
    new Chart(canvas, {
      data: {
        labels: rows.map(function (r) { return r.date; }),
        datasets: [
          {
            type: "line", label: "Revenue", data: rows.map(function (r) { return r.revenue; }),
            borderColor: "#21d4a0", backgroundColor: "rgba(33,212,160,.18)",
            fill: true, tension: .38, pointRadius: 2, yAxisID: "y"
          },
          {
            type: "bar", label: "Orders", data: rows.map(function (r) { return r.orders; }),
            backgroundColor: "rgba(61,139,255,.55)", borderRadius: 6, yAxisID: "y1"
          }
        ]
      },
      options: {
        responsive: true, interaction: { mode: "index", intersect: false },
        plugins: { legend: { labels: { color: "#93a1bd" } } },
        scales: {
          x: { ticks: { color: "#93a1bd" }, grid: { color: "rgba(255,255,255,.05)" } },
          y: { position: "left", ticks: { color: "#93a1bd" }, grid: { color: "rgba(255,255,255,.05)" } },
          y1: { position: "right", ticks: { color: "#93a1bd" }, grid: { drawOnChartArea: false } }
        }
      }
    });
  };

  window.renderEventChart = function (rows) {
    var canvas = document.getElementById("eventChart");
    if (!canvas || typeof Chart === "undefined" || !rows || !rows.length) return;
    new Chart(canvas, {
      type: "line",
      data: {
        labels: rows.map(function (r) { return r.day; }),
        datasets: [{
          label: "Events", data: rows.map(function (r) { return r.total; }),
          borderColor: "#3d8bff", backgroundColor: "rgba(61,139,255,.2)", fill: true, tension: .35
        }]
      },
      options: {
        plugins: { legend: { labels: { color: "#93a1bd" } } },
        scales: {
          x: { ticks: { color: "#93a1bd" }, grid: { color: "rgba(255,255,255,.05)" } },
          y: { ticks: { color: "#93a1bd" }, grid: { color: "rgba(255,255,255,.05)" } }
        }
      }
    });
  };

  document.addEventListener("DOMContentLoaded", function () {
    initReveal();
    initCounters();
  });
})();
