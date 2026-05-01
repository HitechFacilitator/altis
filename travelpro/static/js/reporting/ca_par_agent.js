/**
 * travelpro/static/js/reporting/ca_par_agent.js
 * CA par agent — filtrage dynamique + graphique comparatif.
 */

function formatMontant(val) {
  if (val >= 1_000_000) return (val / 1_000_000).toFixed(1).replace(".", ",") + " M";
  if (val >= 1_000) return Math.round(val).toLocaleString("fr-FR");
  return Math.round(val).toString();
}

let chartAgents = null;

/* ══════════════════════════════════════════════════════
   GRAPHIQUE COMPARATIF AGENTS
══════════════════════════════════════════════════════ */
function initChartAgents(data) {
  const ctx = document.getElementById("chartAgents");
  if (!ctx) return;

  const labels = data.map((d) => d.agent_nom);
  const caEncaisse = data.map((d) => d.ca_encaisse);
  const montantFacture = data.map((d) => d.montant_facture);

  if (chartAgents) {
    chartAgents.destroy();
  }

  chartAgents = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "CA encaissé",
          data: caEncaisse,
          backgroundColor: "rgba(27, 58, 122, 0.85)",
          borderRadius: 5,
          borderSkipped: false,
        },
        {
          label: "Montant facturé",
          data: montantFacture,
          backgroundColor: "rgba(0, 166, 81, 0.25)",
          borderColor: "rgba(0, 166, 81, 0.7)",
          borderWidth: 2,
          borderRadius: 5,
          borderSkipped: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "top",
          align: "end",
          labels: {
            color: "#5A6A84",
            font: { size: 12, family: "'DM Sans', sans-serif" },
            usePointStyle: true,
            pointStyleWidth: 8,
            padding: 16,
          },
        },
        tooltip: {
          backgroundColor: "rgba(26, 35, 64, 0.95)",
          titleColor: "#fff",
          bodyColor: "rgba(255,255,255,0.8)",
          padding: 12,
          cornerRadius: 8,
          callbacks: {
            label: (ctx) =>
              `  ${ctx.dataset.label} : ${formatMontant(ctx.parsed.y)} FCFA`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            color: "#8A99B0",
            font: { size: 11, family: "'DM Sans', sans-serif" },
            maxRotation: 30,
          },
        },
        y: {
          grid: { color: "rgba(238, 242, 247, 0.8)", drawBorder: false },
          ticks: {
            color: "#8A99B0",
            font: { size: 11 },
            callback: (v) => formatMontant(v),
          },
          beginAtZero: true,
        },
      },
    },
  });
}

/* ══════════════════════════════════════════════════════
   MISE À JOUR TABLEAU
══════════════════════════════════════════════════════ */
function updateTableau(data) {
  const tbody = document.getElementById("tbodyAgents");
  if (!tbody) return;

  if (!data.length) {
    tbody.innerHTML = `
      <tr><td colspan="7">
        <div class="dash-empty-state">
          <div class="dash-empty-icon"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/></svg></div>
          <p class="dash-empty-desc">Aucune donnée pour cette période.</p>
        </div>
      </td></tr>`;
    return;
  }

  tbody.innerHTML = data.map((p) => {
    const couleurBar =
      p.taux_recouvrement >= 80
        ? "reporting-mini-bar-green"
        : p.taux_recouvrement >= 50
        ? "reporting-mini-bar-orange"
        : "reporting-mini-bar-red";

    return `
      <tr class="dash-table-row">
        <td>
          <div class="dash-table-contact">
            <div class="dash-table-avatar">${p.agent_nom[0].toUpperCase()}</div>
            <div>
              <div class="dash-table-name">${p.agent_nom}</div>
              <div class="dash-table-sub">${p.agent_email}</div>
            </div>
          </div>
        </td>
        <td><span class="reporting-count-badge">${p.nb_factures_emises}</span></td>
        <td><span class="reporting-count-badge reporting-count-badge-green">${p.nb_factures_validees}</span></td>
        <td><span class="dash-amount">${formatMontant(p.montant_facture)} FCFA</span></td>
        <td><span class="dash-amount reporting-ca-value">${formatMontant(p.ca_encaisse)} FCFA</span></td>
        <td>
          <div class="reporting-taux-wrap">
            <div class="reporting-mini-bar">
              <div class="reporting-mini-bar-fill ${couleurBar}" style="width: ${p.taux_recouvrement}%"></div>
            </div>
            <span class="reporting-taux-val">${p.taux_recouvrement}%</span>
          </div>
        </td>
        <td><span class="dash-tag">${p.nb_clients}</span></td>
      </tr>`;
  }).join("");
}

/* ══════════════════════════════════════════════════════
   MISE À JOUR TOTAUX
══════════════════════════════════════════════════════ */
function updateTotaux(data) {
  const totalCA = data.reduce((s, p) => s + p.ca_encaisse, 0);
  const totalFacture = data.reduce((s, p) => s + p.montant_facture, 0);
  const totalEmises = data.reduce((s, p) => s + p.nb_factures_emises, 0);

  const el = (id) => document.getElementById(id);
  if (el("totalCA"))
    el("totalCA").innerHTML = `${formatMontant(totalCA)} <span class="reporting-kpi-devise">FCFA</span>`;
  if (el("totalFacture"))
    el("totalFacture").innerHTML = `${formatMontant(totalFacture)} <span class="reporting-kpi-devise">FCFA</span>`;
  if (el("totalEmises")) el("totalEmises").textContent = totalEmises;
}

/* ══════════════════════════════════════════════════════
   FILTRAGE
══════════════════════════════════════════════════════ */
function filtrer() {
  const annee = document.getElementById("filtreAnnee")?.value;
  const mois = document.getElementById("filtreMois")?.value;
  const url = window.REPORTING_URLS?.agentsApi;
  if (!url) return;

  const params = new URLSearchParams({ annee });
  if (mois) params.set("mois", mois);

  fetch(`${url}?${params}`, { headers: { "X-Requested-With": "XMLHttpRequest" } })
    .then((r) => r.json())
    .then((data) => {
      if (!data.success) return;
      const perfs = data.performances;
      initChartAgents(perfs);
      updateTableau(perfs);
      updateTotaux(perfs);
    })
    .catch((err) => console.error("Erreur filtrage agents :", err));
}

/* ══════════════════════════════════════════════════════
   INIT
══════════════════════════════════════════════════════ */
document.addEventListener("DOMContentLoaded", () => {
  const data = window.PERFORMANCES_DATA || [];
  initChartAgents(data);

  document.getElementById("btnFiltrer")?.addEventListener("click", filtrer);

  // Enter sur les selects
  ["filtreAnnee", "filtreMois"].forEach((id) => {
    document.getElementById(id)?.addEventListener("change", filtrer);
  });
});