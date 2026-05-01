/**
 * client_manager.js
 * Gestion des modals et interactions AJAX — page Clients
 * Suit le même pattern que prospect_manager.js
 */

/* ═══════════════════════════════════════════════
   INITIALISATION
═══════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  initSearch();
  initDetailButtons();
  initEditButtons();
  initAssignButtons();
  initArchiveButtons();
  initModifierForm();
  initAssignerForm();
  initArchiverForm();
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
      const q = input.value.trim();
      const url = new URL(window.location.href);
      if (q) url.searchParams.set('q', q);
      else url.searchParams.delete('q');
      url.searchParams.delete('page');
      window.location.href = url.toString();
    }, 500);
  });
}

/* ═══════════════════════════════════════════════
   ÉTAT COURANT (id du client ouvert dans le modal détail)
═══════════════════════════════════════════════ */
let currentClientId = null;

/* ═══════════════════════════════════════════════
   MODAL DÉTAIL
═══════════════════════════════════════════════ */
function initDetailButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-voir-detail');
    if (!btn) return;
    const id = btn.dataset.id;
    ouvrirDetail(id);
  });
}

async function ouvrirDetail(id) {
  currentClientId = id;
  openModal('modalDetail');

  const loading = document.getElementById('detail-loading');
  const content = document.getElementById('detail-content');
  const error = document.getElementById('detail-error');

  loading.classList.remove('hidden');
  content.classList.add('hidden');
  error.classList.add('hidden');

  try {
    const data = await apiGet(window.CLIENTS_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    remplirDetail(data.client, data.voyages || []);
    loading.classList.add('hidden');
    content.classList.remove('hidden');
  } catch (err) {
    loading.classList.add('hidden');
    error.textContent = err.message || 'Impossible de charger les données.';
    error.classList.remove('hidden');
  }
}

function remplirDetail(c, voyages) {
  // Avatar & titre
  const avatar = document.getElementById('detail-avatar');
  const nomEl = document.getElementById('detail-nom');
  const subtitle = document.getElementById('detail-subtitle');

  if (avatar) { avatar.textContent = (c.nom_complet || '?')[0].toUpperCase(); }
  if (nomEl) { nomEl.textContent = c.nom_complet; }
  if (subtitle) { subtitle.textContent = c.email; }

  // Badge statut
  const badgeContainer = document.getElementById('detail-statut-badge');
  if (badgeContainer) {
    badgeContainer.innerHTML = `<span class="prospect-badge prospect-badge-${c.statut}">${c.statut_display}</span>`;
  }

  // Champs
  setField('detail-email', c.email, true);
  setField('detail-telephone', c.telephone || '—');
  setField('detail-agent', c.agent_nom || 'Non assigné');
  setField('detail-conversion', c.date_conversion || '—');
  setField('detail-naissance', c.date_naissance || '—');
  setField('detail-passeport', c.num_passeport || '—');
  setField('detail-adresse', c.adresse || '—');
  setField('detail-preferences', c.preferences_voyage || '—');

  // Expiration passeport avec indicateur
  const expEl = document.getElementById('detail-expiration');
  if (expEl) {
    if (c.expiration_passeport) {
      let html = c.expiration_passeport;
      if (c.passeport_expire) {
        html = `<span class="dash-date-retard">⚠ ${c.expiration_passeport} — Expiré</span>`;
      } else if (c.passeport_expire_bientot) {
        html = `<span style="color: var(--color-warning, #f59e0b);">⚠ ${c.expiration_passeport} — Expire bientôt</span>`;
      }
      expEl.innerHTML = html;
    } else {
      expEl.textContent = '—';
    }
  }

  // Stocker l'id pour le bouton "éditer depuis détail"
  const btnEditerDetail = document.querySelector('.btn-editer-depuis-detail');
  if (btnEditerDetail) {
    btnEditerDetail.dataset.id = c.id;
  }

  // Historique voyages
  remplirVoyages(voyages);
}

function setField(id, value, isLink = false) {
  const el = document.getElementById(id);
  if (!el) return;
  if (isLink) {
    el.textContent = value;
    el.href = `mailto:${value}`;
  } else {
    el.textContent = value;
  }
}

function remplirVoyages(voyages) {
  const container = document.getElementById('voyages-entries');
  if (!container) return;

  if (!voyages || voyages.length === 0) {
    container.innerHTML = '<div class="modal-journal-empty">Aucun voyage enregistré.</div>';
    return;
  }

  container.innerHTML = voyages.map(v => `
    <div class="modal-journal-entry">
      <div class="modal-journal-entry-header">
        <span class="modal-note-type">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <polyline points="12 6 12 12 16 14"/>
          </svg>
          ${v.destination}
        </span>
        <span class="modal-journal-date">${v.date_depart} → ${v.date_retour}</span>
      </div>
      <div class="modal-journal-entry-body">
        ${v.nb_voyageurs} voyageur${v.nb_voyageurs > 1 ? 's' : ''}
        ${v.prestations ? ' · ' + v.prestations : ''}
      </div>
    </div>
  `).join('');
}

/* ═══════════════════════════════════════════════
   MODAL MODIFIER
═══════════════════════════════════════════════ */
function initEditButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-editer, .btn-editer-depuis-detail');
    if (!btn) return;
    const id = btn.dataset.id || currentClientId;
    if (id) ouvrirModifier(id);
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
    const data = await apiGet(window.CLIENTS_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    const c = data.client;

    document.getElementById('modifier-id').value = c.id;
    document.getElementById('modifier-adresse').value = c.adresse || '';
    document.getElementById('modifier-preferences').value = c.preferences_voyage || '';
    document.getElementById('modifier-naissance').value = c.date_naissance || '';
    document.getElementById('modifier-passeport').value = c.num_passeport || '';
    document.getElementById('modifier-expiration').value = c.expiration_passeport || '';

    const statutSel = document.getElementById('modifier-statut');
    if (statutSel) {
      statutSel.value = c.statut;
    }

    const subtitle = document.getElementById('modifier-subtitle');
    if (subtitle) subtitle.textContent = c.nom_complet;

    loading.classList.add('hidden');
    form.classList.remove('hidden');
  } catch (err) {
    loading.classList.add('hidden');
    errEl.textContent = err.message || 'Impossible de charger les données.';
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
    btn.textContent = 'Enregistrement…';

    const payload = {
      adresse:              document.getElementById('modifier-adresse').value.trim(),
      preferences_voyage:   document.getElementById('modifier-preferences').value.trim(),
      date_naissance:       document.getElementById('modifier-naissance').value || null,
      num_passeport:        document.getElementById('modifier-passeport').value.trim(),
      expiration_passeport: document.getElementById('modifier-expiration').value || null,
      statut:               document.getElementById('modifier-statut').value,
    };

    try {
      const data = await apiPost(window.CLIENTS_URLS.update(id), payload);
      if (!data.success) {
        errEl.textContent = data.message || 'Erreur lors de la mise à jour.';
        errEl.classList.remove('hidden');
        return;
      }
      closeModal('modalModifier');
      showToast(data.message || 'Client mis à jour.', 'success');
      mettreAJourLigne(data.client);
    } catch (err) {
      errEl.textContent = 'Erreur réseau. Veuillez réessayer.';
      errEl.classList.remove('hidden');
    } finally {
      btn.disabled = false;
      btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <polyline points="20 6 9 17 4 12"/>
        </svg>
        Enregistrer`;
    }
  });
}

/* ═══════════════════════════════════════════════
   MODAL ASSIGNER UN AGENT
═══════════════════════════════════════════════ */
function initAssignButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-assigner');
    if (!btn) return;
    const id = btn.dataset.id;
    const nom = btn.dataset.nom;
    document.getElementById('assigner-id').value = id;
    const subtitle = document.getElementById('assigner-subtitle');
    if (subtitle) subtitle.textContent = nom;
    openModal('modalAssigner');
  });
}

function initAssignerForm() {
  document.getElementById('btnAnnulerAssigner')?.addEventListener('click', () => closeModal('modalAssigner'));

  document.getElementById('btnConfirmerAssigner')?.addEventListener('click', async () => {
    const id = document.getElementById('assigner-id').value;
    const agentId = document.getElementById('assigner-agent').value;
    const btn = document.getElementById('btnConfirmerAssigner');

    btn.disabled = true;
    btn.textContent = 'Assignation…';

    try {
      const data = await apiPost(window.CLIENTS_URLS.assign(id), { agent_id: agentId });
      if (!data.success) {
        showToast(data.message || 'Erreur lors de l\'assignation.', 'error');
        return;
      }
      closeModal('modalAssigner');
      showToast(data.message || 'Agent assigné.', 'success');
      mettreAJourLigne(data.client);
    } catch (err) {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <polyline points="20 6 9 17 4 12"/>
        </svg>
        Assigner`;
    }
  });
}

/* ═══════════════════════════════════════════════
   MODAL ARCHIVER
═══════════════════════════════════════════════ */
function initArchiveButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-archiver');
    if (!btn) return;
    document.getElementById('archiver-id').value = btn.dataset.id;
    document.getElementById('archiver-nom').textContent = btn.dataset.nom;
    openModal('modalArchiver');
  });
}

function initArchiverForm() {
  document.getElementById('btnAnnulerArchiver')?.addEventListener('click', () => closeModal('modalArchiver'));

  document.getElementById('btnConfirmerArchiver')?.addEventListener('click', async () => {
    const id = document.getElementById('archiver-id').value;
    const btn = document.getElementById('btnConfirmerArchiver');

    btn.disabled = true;
    btn.textContent = 'Archivage…';

    try {
      const data = await apiPost(window.CLIENTS_URLS.archive(id), {});
      if (!data.success) {
        showToast(data.message || 'Erreur lors de l\'archivage.', 'error');
        return;
      }
      closeModal('modalArchiver');
      showToast(data.message || 'Client archivé.', 'success');
      // Supprimer la ligne du tableau
      const row = document.getElementById(`row-${id}`);
      if (row) {
        row.style.transition = 'opacity 0.3s';
        row.style.opacity = '0';
        setTimeout(() => row.remove(), 300);
      }
    } catch (err) {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline points="3 6 5 6 21 6"/>
          <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>
        </svg>
        Archiver`;
    }
  });
}

/* ═══════════════════════════════════════════════
   MISE À JOUR DE LA LIGNE DU TABLEAU
═══════════════════════════════════════════════ */
function mettreAJourLigne(c) {
  const row = document.getElementById(`row-${c.id}`);
  if (!row) return;

  // Statut badge
  const badgeEl = row.querySelector('.prospect-badge');
  if (badgeEl) {
    badgeEl.className = `prospect-badge prospect-badge-${c.statut}`;
    badgeEl.textContent = c.statut_display;
  }

  // Agent
  const cells = row.querySelectorAll('td');
  if (cells[1]) {
    cells[1].innerHTML = c.agent_nom && c.agent_nom !== 'Non assigné'
      ? `<span class="dash-tag">${c.agent_nom}</span>`
      : `<span class="dash-empty-val">Non assigné</span>`;
  }

  // Passeport expiration
  if (cells[2] && c.expiration_passeport) {
    let html = `<span class="dash-date">${c.expiration_passeport}</span>`;
    if (c.passeport_expire) {
      html = `<span class="dash-date-retard">⚠ Expiré</span>`;
    } else if (c.passeport_expire_bientot) {
      html = `<span style="color:var(--color-warning,#f59e0b);">⚠ ${c.expiration_passeport}</span>`;
    }
    cells[2].innerHTML = html;
  }
}