/**
 * travelpro/static/js/reporting/impayes.js
 * Suivi des impayés — relance email + recherche.
 */

/* ══════════════════════════════════════════════════════
   RELANCE EMAIL
══════════════════════════════════════════════════════ */
function relancerImpaye(id, numero, clientNom) {
  if (!confirm(`Envoyer un email de relance pour la facture ${numero} (${clientNom}) ?`)) {
    return;
  }

  const urlFn = window.REPORTING_URLS?.relancerImpaye;
  if (!urlFn) return;

  const url = urlFn(id);
  const btn = document.querySelector(`.btn-relancer-impaye[data-id="${id}"]`);
  if (btn) {
    btn.classList.add("btn-loading");
    btn.disabled = true;
  }

  fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": getCsrf(),
    },
    body: JSON.stringify({}),
  })
    .then((r) => r.json())
    .then((data) => {
      if (btn) {
        btn.classList.remove("btn-loading");
        btn.disabled = false;
      }
      if (data.success) {
        if (typeof showToast === "function") {
          showToast(data.message, "success");
        }
        // Marquer la ligne comme relancée
        const row = document.getElementById(`row-impaye-${id}`);
        if (row) {
          row.classList.add("reporting-row-relance-ok");
        }
      } else {
        if (typeof showToast === "function") {
          showToast(data.message || "Erreur lors de la relance.", "error");
        }
      }
    })
    .catch((err) => {
      console.error("Erreur relance :", err);
      if (btn) {
        btn.classList.remove("btn-loading");
        btn.disabled = false;
      }
      if (typeof showToast === "function") {
        showToast("Erreur réseau. Réessayez.", "error");
      }
    });
}

/* ══════════════════════════════════════════════════════
   RECHERCHE EN DIRECT
══════════════════════════════════════════════════════ */
function initRecherche() {
  const input = document.getElementById("searchInput");
  if (!input) return;

  let timer;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const q = input.value.trim();
      const url = new URL(window.location.href);
      if (q) {
        url.searchParams.set("q", q);
      } else {
        url.searchParams.delete("q");
      }
      url.searchParams.delete("page");
      window.location.href = url.toString();
    }, 500);
  });
}

/* ══════════════════════════════════════════════════════
   INIT
══════════════════════════════════════════════════════ */
document.addEventListener("DOMContentLoaded", () => {
  initRecherche();

  // Délégation événements sur boutons relance
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-relancer-impaye");
    if (!btn) return;
    const id = btn.dataset.id;
    const numero = btn.dataset.numero;
    const clientNom = btn.dataset.client;
    relancerImpaye(id, numero, clientNom);
  });
});