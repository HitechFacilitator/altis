/**
 * devis_manager.js
 * Gestion des modals et interactions AJAX — page Devis
 */

document.addEventListener('DOMContentLoaded', () => {
  initSearch();
  initCreerForm();
  initDetailButtons();
  initEditButtons();
  initModifierForm();
  initAccepterButtons();
  initRefuserButtons();
  initConvertirButtons();
  initConvertirForm();
  initTTCPreview();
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
   CALCUL TTC EN TEMPS RÉEL
═══════════════════════════════════════════════ */
function initTTCPreview() {
  const htInput = document.getElementById('creer-montant-ht');
  const tvaInput = document.getElementById('creer-taux-tva');
  const preview = document.getElementById('creer-ttc-preview');
  if (!htInput || !tvaInput || !preview) return;

  function updateTTC() {
    const ht = parseFloat(htInput.value) || 0;
    const tva = parseFloat(tvaInput.value) || 0;
    const ttc = ht * (1 + tva / 100);
    const devise = document.getElementById('creer-devise')?.value || 'FCFA';
    preview.textContent = ttc > 0 ? ttc.toLocaleString('fr-FR', { maximumFractionDigits: 0 }) + ' ' + devise : '—';
  }

  htInput.addEventListener('input', updateTTC);
  tvaInput.addEventListener('input', updateTTC);
}

/* ═══════════════════════════════════════════════
   MODAL CRÉER
═══════════════════════════════════════════════ */
function initCreerForm() {
  document.getElementById('btnOuvrirCreer')?.addEventListener('click', () => openModal('modalCreer'));
  document.getElementById('btnOuvrirCreerEmpty')?.addEventListener('click', () => openModal('modalCreer'));
  document.getElementById('btnAnnulerCreer')?.addEventListener('click', () => closeModal('modalCreer'));

  document.getElementById('btnSauvegarderCreer')?.addEventListener('click', async () => {
    const btn = document.getElementById('btnSauvegarderCreer');
    clearErrors(['err-creer-client', 'err-creer-destination', 'err-creer-date-depart', 'err-creer-montant-ht', 'err-creer-date-validite']);

    const payload = {
      client_id:     document.getElementById('creer-client').value,
      destination:   document.getElementById('creer-destination').value.trim(),
      date_depart:   document.getElementById('creer-date-depart').value,
      date_retour:   document.getElementById('creer-date-retour').value,
      nb_voyageurs:  document.getElementById('creer-voyageurs').value,
      prestations:   document.getElementById('creer-prestations').value.trim(),
      montant_ht:    document.getElementById('creer-montant-ht').value,
      taux_tva:      document.getElementById('creer-taux-tva').value || '0',
      devise:        document.getElementById('creer-devise').value || 'FCFA',
      date_validite: document.getElementById('creer-date-validite').value,
    };

    btn.disabled = true;
    try {
      const data = await apiPost(window.DEVIS_URLS.create, payload);
      if (!data.success) {
        if (data.errors) afficherErrors(data.errors, 'creer');
        else showToast(data.message || 'Erreur.', 'error');
        return;
      }
      closeModal('modalCreer');
      showToast(data.message, 'success');
      ajouterLigneTableau(data.devis);
    } catch {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
    }
  });
}

/* ═══════════════════════════════════════════════
   MODAL DÉTAIL
═══════════════════════════════════════════════ */
function initDetailButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-voir-devis');
    if (!btn) return;
    ouvrirDetail(btn.dataset.id);
  });
}

async function ouvrirDetail(id) {
  openModal('modalDetail');
  const loading = document.getElementById('detail-loading');
  const content = document.getElementById('detail-content');
  const errEl = document.getElementById('detail-error');
  loading.classList.remove('hidden');
  content.classList.add('hidden');
  errEl.classList.add('hidden');

  try {
    const data = await apiGet(window.DEVIS_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    remplirDetail(data.devis);
    loading.classList.add('hidden');
    content.classList.remove('hidden');
  } catch (err) {
    loading.classList.add('hidden');
    errEl.textContent = err.message;
    errEl.classList.remove('hidden');
  }
}

function remplirDetail(d) {
  setText('detail-titre', d.numero);
  setText('detail-subtitle', d.client_nom);
  setText('detail-numero', d.numero);
  setText('detail-client', d.client_nom);
  setText('detail-agent', d.agent_nom);
  setText('detail-destination', d.destination);
  setText('detail-voyageurs', d.nb_voyageurs + ' voyageur' + (d.nb_voyageurs > 1 ? 's' : ''));
  setText('detail-dates', (d.date_depart || '—') + ' → ' + (d.date_retour || '—'));
  setText('detail-validite', d.date_validite || '—');
  setText('detail-ht', formatMontant(d.montant_ht, d.devise));
  setText('detail-tva', d.taux_tva + ' %');
  setText('detail-ttc', formatMontant(d.montant_ttc, d.devise));
  setText('detail-prestations', d.prestations || '—');

  const badge = document.getElementById('detail-statut-badge');
  if (badge) badge.innerHTML = `<span class="fact-badge fact-badge-${d.statut}">${d.statut_display}</span>`;
}

/* ═══════════════════════════════════════════════
   MODAL MODIFIER
═══════════════════════════════════════════════ */
function initEditButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-editer-devis');
    if (!btn) return;
    ouvrirModifier(btn.dataset.id);
  });
}

async function ouvrirModifier(id) {
  openModal('modalModifier');
  const loading = document.getElementById('modifier-loading');
  const form = document.getElementById('modifier-form');
  const errEl = document.getElementById('modifier-error');
  loading.classList.remove('hidden');
  form.classList.add('hidden');
  errEl.classList.add('hidden');

  try {
    const data = await apiGet(window.DEVIS_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    const d = data.devis;

    document.getElementById('modifier-id').value = d.id;
    document.getElementById('modifier-destination').value = d.destination;
    document.getElementById('modifier-voyageurs').value = d.nb_voyageurs;
    document.getElementById('modifier-date-depart').value = d.date_depart;
    document.getElementById('modifier-date-retour').value = d.date_retour;
    document.getElementById('modifier-montant-ht').value = d.montant_ht;
    document.getElementById('modifier-taux-tva').value = d.taux_tva;
    document.getElementById('modifier-date-validite').value = d.date_validite;
    document.getElementById('modifier-devise').value = d.devise;
    document.getElementById('modifier-prestations').value = d.prestations;
    setText('modifier-subtitle', d.numero);

    loading.classList.add('hidden');
    form.classList.remove('hidden');
  } catch (err) {
    loading.classList.add('hidden');
    errEl.textContent = err.message;
    errEl.classList.remove('hidden');
  }
}

function initModifierForm() {
  document.getElementById('btnAnnulerModifier')?.addEventListener('click', () => closeModal('modalModifier'));

  document.getElementById('btnSauvegarderModifier')?.addEventListener('click', async () => {
    const id = document.getElementById('modifier-id').value;
    const btn = document.getElementById('btnSauvegarderModifier');
    const errEl = document.getElementById('modifier-error');
    errEl.classList.add('hidden');
    btn.disabled = true;

    const payload = {
      destination:   document.getElementById('modifier-destination').value.trim(),
      nb_voyageurs:  document.getElementById('modifier-voyageurs').value,
      date_depart:   document.getElementById('modifier-date-depart').value,
      date_retour:   document.getElementById('modifier-date-retour').value,
      montant_ht:    document.getElementById('modifier-montant-ht').value,
      taux_tva:      document.getElementById('modifier-taux-tva').value,
      date_validite: document.getElementById('modifier-date-validite').value,
      devise:        document.getElementById('modifier-devise').value,
      prestations:   document.getElementById('modifier-prestations').value.trim(),
    };

    try {
      const data = await apiPost(window.DEVIS_URLS.update(id), payload);
      if (!data.success) {
        errEl.textContent = data.message;
        errEl.classList.remove('hidden');
        return;
      }
      closeModal('modalModifier');
      showToast(data.message, 'success');
      mettreAJourLigneDevis(data.devis);
    } catch {
      errEl.textContent = 'Erreur réseau.';
      errEl.classList.remove('hidden');
    } finally {
      btn.disabled = false;
    }
  });
}

/* ═══════════════════════════════════════════════
   ACCEPTER / REFUSER
═══════════════════════════════════════════════ */
function initAccepterButtons() {
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.btn-accepter-devis');
    if (!btn) return;
    btn.disabled = true;
    try {
      const data = await apiPost(window.DEVIS_URLS.accepter(btn.dataset.id), {});
      if (!data.success) { showToast(data.message, 'error'); return; }
      showToast(data.message, 'success');
      mettreAJourLigneDevis(data.devis);
    } catch { showToast('Erreur réseau.', 'error'); }
    finally { btn.disabled = false; }
  });
}

function initRefuserButtons() {
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.btn-refuser-devis');
    if (!btn) return;
    if (!confirm('Marquer le devis ' + btn.dataset.numero + ' comme refusé ?')) return;
    btn.disabled = true;
    try {
      const data = await apiPost(window.DEVIS_URLS.refuser(btn.dataset.id), {});
      if (!data.success) { showToast(data.message, 'error'); return; }
      showToast(data.message, 'success');
      mettreAJourLigneDevis(data.devis);
    } catch { showToast('Erreur réseau.', 'error'); }
    finally { btn.disabled = false; }
  });
}

/* ═══════════════════════════════════════════════
   CONVERTIR EN FACTURE
═══════════════════════════════════════════════ */
function initConvertirButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-convertir-devis');
    if (!btn) return;
    document.getElementById('convertir-id').value = btn.dataset.id;
    setText('convertir-subtitle', 'Devis ' + btn.dataset.numero);
    document.getElementById('convertir-echeance').value = '';
    openModal('modalConvertir');
  });
}
function initConvertirForm() {
  document.getElementById('btnAnnulerConvertir')?.addEventListener('click', () => closeModal('modalConvertir'));

  document.getElementById('btnConfirmerConvertir')?.addEventListener('click', async () => {
    const id = document.getElementById('convertir-id').value;
    const echeance = document.getElementById('convertir-echeance').value;
    const btn = document.getElementById('btnConfirmerConvertir');
    const errEl = document.getElementById('err-convertir-echeance');

    errEl.classList.add('hidden');
    if (!echeance) {
      errEl.textContent = 'La date d\'échéance est obligatoire.';
      errEl.classList.remove('hidden');
      return;
    }

    btn.disabled = true;
    try {
      const data = await apiPost(window.DEVIS_URLS.convertir(id), { date_echeance: echeance });
      if (!data.success) {
        errEl.textContent = data.message;
        errEl.classList.remove('hidden');
        return;
      }
      closeModal('modalConvertir');
      showToast(data.message + ' Redirection vers les factures…', 'success');
      
      // Mettre à jour la ligne du devis avec est_converti: true
      mettreAJourLigneDevis({ 
        ...data.devis,  // Assurez-vous que data.devis contient toutes les infos
        statut: 'accepte', 
        est_converti: true 
      });
      
      // Optionnel : redirection vers les factures
      setTimeout(() => { window.location.href = window.DEVIS_URLS.factureList; }, 1800);
    } catch {
      errEl.textContent = 'Erreur réseau.';
      errEl.classList.remove('hidden');
    } finally {
      btn.disabled = false;
    }
  });
}

/* ═══════════════════════════════════════════════
   MISE À JOUR DU TABLEAU
═══════════════════════════════════════════════ */
function ajouterLigneTableau(d) {
  const tbody = document.getElementById('devisTableBody');
  if (!tbody) { window.location.reload(); return; }

  const expire = d.est_expire
    ? `<span class="dash-date-retard">${d.date_validite}</span>`
    : `<span class="dash-date">${d.date_validite}</span>`;

  // Créer les boutons d'actions
  let actionsHtml = `
    <div class="dash-actions">
      <button class="dash-action-btn dash-action-view btn-voir-devis" data-id="${d.id}" title="Voir">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>
        </svg>
      </button>
      <button class="dash-action-btn dash-action-edit btn-editer-devis" data-id="${d.id}" title="Modifier">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
          <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
        </svg>
      </button>`;

  // Ajouter le bouton convertir UNIQUEMENT si statut accepté ET non converti
  if (d.statut === 'accepte' && !d.est_converti) {
    actionsHtml += `
      <button class="dash-action-btn fact-btn-convert btn-convertir-devis" 
              data-id="${d.id}" data-numero="${d.numero}" 
              title="Convertir en facture">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="12" y1="18" x2="12" y2="12"/>
          <line x1="9" y1="15" x2="15" y2="15"/>
        </svg>
      </button>`;
  }

  actionsHtml += `</div>`;

  const tr = document.createElement('tr');
  tr.className = 'dash-table-row dash-row-new';
  tr.id = 'row-' + d.id;
  tr.dataset.id = d.id;
  tr.innerHTML = `
    <td><span class="fact-numero">${d.numero}</span></td>
    <td>
      <div class="dash-table-contact">
        <div class="dash-table-avatar">${d.client_nom[0].toUpperCase()}</div>
        <div>
          <div class="dash-table-name">${d.client_nom}</div>
          <div class="dash-table-sub">${d.agent_nom}</div>
        </div>
      </div>
    </td>
    <td><span class="dash-date">${d.destination}</span></td>
    <td><span class="dash-amount">${formatMontant(d.montant_ttc, d.devise)}</span></td>
    <td>${expire}</td>
    <td><span class="fact-badge fact-badge-${d.statut}">${d.statut_display}</span></td>
    <td>${actionsHtml}</td>`;
  
  tbody.prepend(tr);
}

function mettreAJourLigneDevis(d) {
  const row = document.getElementById('row-' + d.id);
  if (!row) return;

  const badge = row.querySelector('.fact-badge');
  if (badge) {
    badge.className = `fact-badge fact-badge-${d.statut}`;
    badge.textContent = d.statut_display;
  }

  // Masquer boutons selon nouveau statut
  if (d.statut !== 'brouillon') {
    row.querySelectorAll('.btn-editer-devis, .btn-accepter-devis, .btn-refuser-devis').forEach(b => b.remove());
  }
  
  // Ajouter le bouton convertir UNIQUEMENT si statut accepté ET non converti
  if (d.statut === 'accepte' && !d.est_converti) {
    const actions = row.querySelector('.dash-actions');
    if (actions && !actions.querySelector('.btn-convertir-devis')) {
      const btn = document.createElement('button');
      btn.className = 'dash-action-btn fact-btn-convert btn-convertir-devis';
      btn.dataset.id = d.id;
      btn.dataset.numero = d.numero;
      btn.title = 'Convertir en facture';
      btn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
        <polyline points="14 2 14 8 20 8"/>
        <line x1="12" y1="18" x2="12" y2="12"/>
        <line x1="9" y1="15" x2="15" y2="15"/>
      </svg>`;
      actions.appendChild(btn);
    }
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

function clearErrors(ids) {
  ids.forEach(id => {
    const el = document.getElementById(id);
    if (el) { el.textContent = ''; el.classList.add('hidden'); }
  });
}

function afficherErrors(errors, prefix) {
  Object.entries(errors).forEach(([field, msg]) => {
    const el = document.getElementById('err-' + prefix + '-' + field.replace('_', '-'));
    if (el) { el.textContent = msg; el.classList.remove('hidden'); }
  });
}