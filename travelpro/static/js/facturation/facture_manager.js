/**
 * facture_manager.js
 * Gestion des modals et interactions AJAX — page Factures
 */

document.addEventListener('DOMContentLoaded', () => {
  initSearch();
  initDetailButtons();
  initSoumettreButtons();
  initValiderButtons();
  initValiderForm();
  initRejeterButtons();
  initRejeterForm();
  initPaiementButtons();
  initPaiementForm();
  initAnnulerButtons();
});

/* ═══════════════════════════════════════════════
   RECHERCHE LIVE
═══════════════════════════════════════════════ */
function initSearch() {
  const input = document.getElementById('searchInput');
  if (!input) return;
  let timer;
  input.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const url = new URL(window.location.href);
      const q = input.value.trim();
      if (q) url.searchParams.set('q', q); else url.searchParams.delete('q');
      url.searchParams.delete('page');
      window.location.href = url.toString();
    }, 500);
  });
}

/* ═══════════════════════════════════════════════
   MODAL DÉTAIL
═══════════════════════════════════════════════ */
function initDetailButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-voir-facture');
    if (!btn) return;
    ouvrirDetail(btn.dataset.id);
  });
}

async function ouvrirDetail(id) {
  openModal('modalDetail');
  const loading = document.getElementById('detail-loading');
  const content = document.getElementById('detail-content');
  const errEl   = document.getElementById('detail-error');

  loading.classList.remove('hidden');
  content.classList.add('hidden');
  errEl.classList.add('hidden');

  try {
    const data = await apiGet(window.FACTURE_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    remplirDetail(data.facture, data.paiements || []);
    loading.classList.add('hidden');
    content.classList.remove('hidden');
  } catch (err) {
    loading.classList.add('hidden');
    errEl.textContent = err.message;
    errEl.classList.remove('hidden');
  }
}

function remplirDetail(f, paiements) {
  setText('detail-titre', f.numero);
  setText('detail-subtitle', f.client_nom);
  setText('detail-numero', f.numero);
  setText('detail-client', f.client_nom);
  setText('detail-agent', f.agent_nom);
  setText('detail-destination', f.destination);
  setText('detail-voyageurs', f.nb_voyageurs + ' voyageur' + (f.nb_voyageurs > 1 ? 's' : ''));
  setText('detail-emission', f.date_emission || '—');
  setText('detail-echeance', f.date_echeance || '—');
  setText('detail-ht', formatMontant(f.montant_ht, f.devise));
  setText('detail-ttc', formatMontant(f.montant_ttc, f.devise));
  setText('detail-prestations', f.prestations || '—');

  // Badge statut
  const badge = document.getElementById('detail-statut-badge');
  if (badge) {
    badge.innerHTML = `<span class="fact-badge fact-badge-${f.statut}">${f.statut_display}</span>`;
  }

  // Bloc solde — visible si la facture est validée, en retard ou payée
  const soldeBlock = document.getElementById('detail-solde-block');
  if (soldeBlock) {
    if (['validee', 'payee', 'en_retard'].includes(f.statut)) {
      const soldeClass = parseFloat(f.solde_restant) > 0
        ? 'fact-solde-retard'
        : 'fact-solde-ok';
      soldeBlock.innerHTML = `
        <div class="fact-solde-item">
          <span class="fact-solde-label">Payé</span>
          <span class="fact-solde-val">${formatMontant(f.montant_paye, f.devise)}</span>
        </div>
        <div class="fact-solde-item">
          <span class="fact-solde-label">Restant</span>
          <span class="fact-solde-val ${soldeClass}">
            ${formatMontant(f.solde_restant, f.devise)}
          </span>
        </div>`;
    } else {
      soldeBlock.innerHTML = '';
    }
  }

  // Motif de rejet — visible uniquement si statut REJETEE
  const motifBlock = document.getElementById('detail-motif-block');
  const motifEl    = document.getElementById('detail-motif');
  if (motifBlock && motifEl) {
    if (f.statut === 'rejetee' && f.motif_rejet) {
      motifEl.textContent = f.motif_rejet;
      motifBlock.classList.remove('hidden');
    } else {
      motifBlock.classList.add('hidden');
    }
  }

  // Bouton PDF dans le modal détail
  const pdfAction = document.getElementById('detail-pdf-action');
  if (pdfAction) {
    pdfAction.innerHTML = `
      <a class="dash-action-btn fact-btn-pdf"
         href="${window.FACTURE_URLS.exportPdf(f.id)}"
         target="_blank"
         title="Exporter en PDF">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="2">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="12" y1="18" x2="12" y2="12"/>
          <line x1="9" y1="15" x2="15" y2="15"/>
        </svg>
        PDF
      </a>`;
  }

  // Historique paiements
  remplirPaiements(paiements, f.devise);
}

function remplirPaiements(paiements, devise) {
  const container = document.getElementById('paiements-entries');
  if (!container) return;

  if (!paiements || paiements.length === 0) {
    container.innerHTML = '<div class="modal-journal-empty">Aucun paiement enregistré.</div>';
    return;
  }

  container.innerHTML = paiements.map(p => `
    <div class="modal-note-entry">
      <div class="modal-note-meta">
        <span class="modal-note-type">${escHtml(p.mode_paiement)}</span>
        <span class="modal-note-author">${escHtml(p.enregistre_par_nom)}</span>
        <span class="modal-note-date">${escHtml(p.date_paiement)}</span>
      </div>
      <div class="modal-note-content">
        ${formatMontant(p.montant, devise)}
        ${p.reference ? ' · Réf : ' + escHtml(p.reference) : ''}
      </div>
    </div>`
  ).join('');
}

/* ═══════════════════════════════════════════════
   SOUMETTRE AU DIRECTEUR
═══════════════════════════════════════════════ */
function initSoumettreButtons() {
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.btn-soumettre-facture');
    if (!btn) return;
    if (!confirm(`Soumettre la facture ${btn.dataset.numero} au Directeur ?`)) return;
    btn.disabled = true;
    try {
      const data = await apiPost(window.FACTURE_URLS.soumettre(btn.dataset.id), {});
      if (!data.success) { showToast(data.message, 'error'); return; }
      showToast(data.message, 'success');
      mettreAJourLigne(data.facture);
    } catch {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
    }
  });
}

/* ═══════════════════════════════════════════════
   VALIDER
═══════════════════════════════════════════════ */
function initValiderButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-valider-facture');
    if (!btn) return;
    document.getElementById('valider-id').value = btn.dataset.id;
    setText('valider-numero', btn.dataset.numero);
    openModal('modalValider');
  });
}

function initValiderForm() {
  document.getElementById('btnAnnulerValider')
    ?.addEventListener('click', () => closeModal('modalValider'));

  document.getElementById('btnConfirmerValider')
    ?.addEventListener('click', async () => {
      const id  = document.getElementById('valider-id').value;
      const btn = document.getElementById('btnConfirmerValider');
      btn.disabled = true;
      try {
        const data = await apiPost(window.FACTURE_URLS.valider(id), {});
        if (!data.success) { showToast(data.message, 'error'); return; }
        closeModal('modalValider');
        showToast(data.message, 'success');
        mettreAJourLigne(data.facture);
      } catch {
        showToast('Erreur réseau.', 'error');
      } finally {
        btn.disabled = false;
      }
    });
}

/* ═══════════════════════════════════════════════
   REJETER
═══════════════════════════════════════════════ */
function initRejeterButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-rejeter-facture');
    if (!btn) return;
    document.getElementById('rejeter-id').value = btn.dataset.id;
    setText('rejeter-subtitle', 'Facture ' + btn.dataset.numero);
    document.getElementById('rejeter-motif').value = '';
    document.getElementById('err-rejeter-motif').classList.add('hidden');
    openModal('modalRejeter');
  });
}

function initRejeterForm() {
  document.getElementById('btnAnnulerRejeter')
    ?.addEventListener('click', () => closeModal('modalRejeter'));

  document.getElementById('btnConfirmerRejeter')
    ?.addEventListener('click', async () => {
      const id    = document.getElementById('rejeter-id').value;
      const motif = document.getElementById('rejeter-motif').value.trim();
      const btn   = document.getElementById('btnConfirmerRejeter');
      const errEl = document.getElementById('err-rejeter-motif');

      errEl.classList.add('hidden');
      if (!motif) {
        errEl.textContent = 'Le motif est obligatoire.';
        errEl.classList.remove('hidden');
        return;
      }

      btn.disabled = true;
      try {
        const data = await apiPost(window.FACTURE_URLS.rejeter(id), { motif });
        if (!data.success) { showToast(data.message, 'error'); return; }
        closeModal('modalRejeter');
        showToast(data.message, 'success');
        mettreAJourLigne(data.facture);
      } catch {
        showToast('Erreur réseau.', 'error');
      } finally {
        btn.disabled = false;
      }
    });
}

/* ═══════════════════════════════════════════════
   ENREGISTRER UN PAIEMENT
═══════════════════════════════════════════════ */
function initPaiementButtons() {
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.btn-paiement-facture');
    if (!btn) return;

    const id = btn.dataset.id;

    // Charger le solde restant avant d'ouvrir le modal
    try {
      const data = await apiGet(window.FACTURE_URLS.detail(id));
      if (data.success) {
        const soldeInfo = document.getElementById('paiement-solde-info');
        if (soldeInfo) {
          soldeInfo.textContent = `Solde restant : ${formatMontant(data.facture.solde_restant, data.facture.devise)}`;
        }
      }
    } catch {
      // Silencieux — l'info solde est optionnelle
    }

    document.getElementById('paiement-id').value = id;
    setText('paiement-subtitle', 'Facture ' + btn.dataset.numero);

    // Pré-remplir date avec aujourd'hui
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('paiement-date').value = today;
    document.getElementById('paiement-montant').value = '';
    document.getElementById('paiement-mode').value = '';
    document.getElementById('paiement-reference').value = '';

    ['err-paiement-date', 'err-paiement-montant', 'err-paiement-mode'].forEach(errId => {
      document.getElementById(errId)?.classList.add('hidden');
    });

    openModal('modalPaiement');
  });
}

function initPaiementForm() {
  document.getElementById('btnAnnulerPaiement')
    ?.addEventListener('click', () => closeModal('modalPaiement'));

  document.getElementById('btnConfirmerPaiement')
    ?.addEventListener('click', async () => {
      const id  = document.getElementById('paiement-id').value;
      const btn = document.getElementById('btnConfirmerPaiement');

      ['err-paiement-date', 'err-paiement-montant', 'err-paiement-mode'].forEach(errId => {
        document.getElementById(errId)?.classList.add('hidden');
      });

      const payload = {
        date_paiement: document.getElementById('paiement-date').value,
        montant:       document.getElementById('paiement-montant').value,
        mode_paiement: document.getElementById('paiement-mode').value,
        reference:     document.getElementById('paiement-reference').value.trim(),
      };

      btn.disabled = true;
      try {
        const data = await apiPost(window.FACTURE_URLS.paiement(id), payload);
        if (!data.success) {
          if (data.errors) {
            const map = {
              date_paiement: 'date',
              montant:       'montant',
              mode_paiement: 'mode',
            };
            Object.entries(data.errors).forEach(([k, v]) => {
              const el = document.getElementById('err-paiement-' + (map[k] || k));
              if (el) { el.textContent = v; el.classList.remove('hidden'); }
            });
          } else {
            showToast(data.message, 'error');
          }
          return;
        }
        closeModal('modalPaiement');
        showToast(data.message, 'success');
        mettreAJourLigne(data.facture);
      } catch {
        showToast('Erreur réseau.', 'error');
      } finally {
        btn.disabled = false;
      }
    });
}

/* ═══════════════════════════════════════════════
   ANNULER (Admin uniquement)
═══════════════════════════════════════════════ */
function initAnnulerButtons() {
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.btn-annuler-facture');
    if (!btn) return;
    if (!confirm(`Annuler définitivement la facture ${btn.dataset.numero} ?`)) return;
    btn.disabled = true;
    try {
      const data = await apiPost(window.FACTURE_URLS.annuler(btn.dataset.id), {});
      if (!data.success) { showToast(data.message, 'error'); return; }
      showToast(data.message, 'success');
      mettreAJourLigne(data.facture);
    } catch {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
    }
  });
}

/* ═══════════════════════════════════════════════
   MISE À JOUR DE LA LIGNE DU TABLEAU
═══════════════════════════════════════════════ */
function mettreAJourLigne(f) {
  const row = document.getElementById('row-' + f.id);
  if (!row) return;

  // Badge statut
  const badge = row.querySelector('.fact-badge');
  if (badge) {
    badge.className   = `fact-badge fact-badge-${f.statut}`;
    badge.textContent = f.statut_display;
  }

  // Montant payé
  const cells = row.querySelectorAll('td');
  if (cells[4]) {
    cells[4].innerHTML = parseFloat(f.montant_paye) > 0
      ? `<span class="dash-amount">${formatMontant(f.montant_paye, f.devise)}</span>`
      : '<span class="dash-empty-val">—</span>';
  }

  // Mise à jour des boutons d'action selon le nouveau statut
  const actions = row.querySelector('.dash-actions');
  if (!actions) return;

  if (f.statut === 'soumise') {
    actions.querySelectorAll('.btn-soumettre-facture').forEach(b => b.remove());
  }

  if (f.statut === 'validee') {
    actions.querySelectorAll(
      '.btn-valider-facture, .btn-rejeter-facture, .btn-soumettre-facture'
    ).forEach(b => b.remove());
  }

  if (f.statut === 'rejetee') {
    actions.querySelectorAll(
      '.btn-valider-facture, .btn-rejeter-facture'
    ).forEach(b => b.remove());
  }

  if (f.statut === 'payee' || f.statut === 'annulee') {
    actions.querySelectorAll(
      '.btn-paiement-facture, .btn-valider-facture, ' +
      '.btn-rejeter-facture, .btn-annuler-facture, .btn-soumettre-facture'
    ).forEach(b => b.remove());
  }
}

/* ═══════════════════════════════════════════════
   UTILITAIRES
═══════════════════════════════════════════════ */
function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value || '—';
}

function formatMontant(val, devise) {
  const n = parseFloat(val);
  if (isNaN(n)) return '—';
  return n.toLocaleString('fr-FR', { maximumFractionDigits: 0 }) + ' ' + (devise || '');
}

function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}