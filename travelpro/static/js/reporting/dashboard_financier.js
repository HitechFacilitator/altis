/**
 * travelpro/static/js/reporting/dashboard_financier.js
 * Dashboard financier — graphiques Chart.js + refresh KPIs temps réel.
 */

/* ══════════════════════════════════════════════════════
   FORMATAGE
══════════════════════════════════════════════════════ */
function formatMontant(val) {
  if (val >= 1_000_000) {
    return (val / 1_000_000).toFixed(1).replace(".", ",") + " M";
  }
  if (val >= 1_000) {
    return Math.round(val).toLocaleString("fr-FR");
  }
  return Math.round(val).toString();
}

/* ══════════════════════════════════════════════════════
   GRAPHIQUE ÉVOLUTION 12 MOIS
══════════════════════════════════════════════════════ */
function initChartEvolution() {
  const data = window.EVOLUTION_DATA || [];
  if (!data.length) return;

  const ctx = document.getElementById("chartEvolution");
  if (!ctx) return;

  const labels = data.map((d) => d.label);
  const caEncaisse = data.map((d) => d.ca_encaisse);
  const caFacture = data.map((d) => d.ca_facture);

  new Chart(ctx, {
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
          order: 1,
        },
        {
          label: "CA facturé",
          data: caFacture,
          type: "line",
          borderColor: "rgba(0, 166, 81, 0.9)",
          backgroundColor: "rgba(0, 166, 81, 0.08)",
          borderWidth: 2,
          pointRadius: 4,
          pointHoverRadius: 6,
          pointBackgroundColor: "#00A651",
          tension: 0.35,
          fill: true,
          order: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: "index",
        intersect: false,
      },
      plugins: {
        legend: { display: false },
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
          },
        },
        y: {
          grid: {
            color: "rgba(238, 242, 247, 0.8)",
            drawBorder: false,
          },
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
   GRAPHIQUE DONUT STATUTS
══════════════════════════════════════════════════════ */
function initChartStatuts() {
  const ctx = document.getElementById("chartStatuts");
  if (!ctx) return;

  // Données depuis le template via les KPIs globaux
  const kpis = window._KPIS_DATA || {};
  const soumises = kpis.nb_soumises || 0;
  const valideesNonPayees = kpis.nb_validees_non_payees || 0;
  const impayes = kpis.nb_impayes || 0;

  // Calcul rough du reste (payées ce mois)
  const autres = Math.max(0, 10 - soumises - valideesNonPayees - impayes);

  new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["À valider", "Validées", "Impayées", "Payées"],
      datasets: [
        {
          data: [soumises, valideesNonPayees, impayes, autres],
          backgroundColor: [
            "rgba(66, 153, 225, 0.85)",
            "rgba(246, 173, 85, 0.85)",
            "rgba(229, 62, 62, 0.85)",
            "rgba(0, 166, 81, 0.85)",
          ],
          borderWidth: 0,
          hoverOffset: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            color: "#5A6A84",
            font: { size: 12, family: "'DM Sans', sans-serif" },
            padding: 16,
            usePointStyle: true,
            pointStyleWidth: 8,
          },
        },
        tooltip: {
          backgroundColor: "rgba(26, 35, 64, 0.95)",
          titleColor: "#fff",
          bodyColor: "rgba(255,255,255,0.8)",
          padding: 10,
          cornerRadius: 8,
        },
      },
    },
  });
}

/* ══════════════════════════════════════════════════════
   REFRESH KPIs EN TEMPS RÉEL
══════════════════════════════════════════════════════ */
function refreshKPIs() {
  const url = window.REPORTING_URLS?.kpisApi;
  if (!url) return;

  fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
    .then((r) => r.json())
    .then((data) => {
      if (!data.success) return;
      const k = data.kpis;

      // Mise à jour valeurs
      const el = (id) => document.getElementById(id);
      if (el("kpiCaMois"))
        el("kpiCaMois").innerHTML =
          `${formatMontant(k.ca_mois)} <span class="reporting-kpi-devise">FCFA</span>`;
      if (el("kpiCaAnnee"))
        el("kpiCaAnnee").innerHTML =
          `${formatMontant(k.ca_annee)} <span class="reporting-kpi-devise">FCFA</span>`;
      if (el("kpiTauxRecouvrement"))
        el("kpiTauxRecouvrement").innerHTML =
          `${k.taux_recouvrement}<span class="reporting-kpi-devise">%</span>`;
      if (el("progressRecouvrement"))
        el("progressRecouvrement").style.width = `${k.taux_recouvrement}%`;
      if (el("kpiImpayes"))
        el("kpiImpayes").innerHTML =
          `${k.nb_impayes} <span class="reporting-kpi-devise">factures</span>`;
      if (el("kpiImpayesMontant"))
        el("kpiImpayesMontant").textContent =
          `${formatMontant(k.montant_impayes)} FCFA dus`;
      if (el("kpiSoumises")) el("kpiSoumises").textContent = k.nb_soumises;
      if (el("kpiValidees")) el("kpiValidees").textContent = k.nb_validees_non_payees;
      if (el("kpiNouveauxClients")) el("kpiNouveauxClients").textContent = k.nb_nouveaux_clients;
      if (el("kpiNouveauxProspects")) el("kpiNouveauxProspects").textContent = k.nb_nouveaux_prospects;

      if (typeof showToast === "function") {
        showToast("Données actualisées.", "success");
      }
    })
    .catch((err) => console.error("Erreur refresh KPIs :", err));
}

/* ══════════════════════════════════════════════════════
   INIT
══════════════════════════════════════════════════════ */
document.addEventListener("DOMContentLoaded", () => {
  // Stocker les KPIs depuis le template pour le donut
  window._KPIS_DATA = {
    nb_soumises: parseInt(document.getElementById("kpiSoumises")?.textContent || "0"),
    nb_validees_non_payees: parseInt(document.getElementById("kpiValidees")?.textContent || "0"),
    nb_impayes: parseInt(document.getElementById("kpiImpayes")?.textContent || "0"),
  };

  initChartEvolution();
  initChartStatuts();

  // Bouton actualiser
  document.getElementById("btnRefreshKPIs")?.addEventListener("click", () => {
    refreshKPIs();
  });

  // Auto-refresh toutes les 5 minutes
  setInterval(refreshKPIs, 5 * 60 * 1000);
});