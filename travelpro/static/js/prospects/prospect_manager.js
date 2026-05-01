/**
 * travelpro/static/js/prospects/prospect_manager.js
 * Gestion complète CRUD des prospects via modals + toasts
 */

(function () {
  'use strict';

  /* ═══════════════════════════════════════════════
     ÉTAT GLOBAL
  ═══════════════════════════════════════════════ */
  const state = {
    currentDetailId: null,
  };

  /* ═══════════════════════════════════════════════
     UTILITAIRES
  ═══════════════════════════════════════════════ */

  function toast(message, type = 'success') {
    if (window.notificationManager) {
      switch (type) {
        case 'success': window.notificationManager.showSuccess(message); break;
        case 'error':   window.notificationManager.showError(message);   break;
        case 'warning': window.notificationManager.showWarning(message); break;
        default:        window.notificationManager.showInfo(message);    break;
      }
    }
  }

  function getCsrf() {
    const metaToken = document.querySelector('meta[name="csrf-token"]');
    if (metaToken && metaToken.getAttribute('content')) {
      return metaToken.getAttribute('content');
    }
    const cookieValue = document.cookie.split('; ')
      .find(row => row.startsWith('csrftoken='))
      ?.split('=')[1];
    if (cookieValue) return cookieValue;
    console.warn('CSRF token not found!');
    return '';
  }

  async function apiPost(url, data = {}) {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrf(),
      },
      body: JSON.stringify(data),
    });
    return res.json();
  }

  async function apiGet(url) {
    const res = await fetch(url, {
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    });
    return res.json();
  }

  function setLoading(btn, loading) {
    if (loading) {
      btn.classList.add('btn-loading');
      btn.disabled = true;
    } else {
      btn.classList.remove('btn-loading');
      btn.disabled = false;
    }
  }

  function showEl(el)  { el?.classList.remove('hidden'); }
  function hideEl(el)  { el?.classList.add('hidden'); }

  /* ─── Erreurs de champs ─── */
  function clearErrors(prefix) {
    document.querySelectorAll(`[id^="err-${prefix}-"]`).forEach(el => {
      el.textContent = '';
      hideEl(el);
    });
    document.querySelectorAll(`[id^="${prefix}-"]`).forEach(input => {
      input.classList.remove('modal-input-error');
    });
  }

  function showErrors(prefix, errors) {
    Object.entries(errors).forEach(([field, msg]) => {
      const errEl = document.getElementById(`err-${prefix}-${field}`);
      const input = document.getElementById(`${prefix}-${field}`);
      if (errEl) { errEl.textContent = msg; showEl(errEl); }
      if (input)  { input.classList.add('modal-input-error'); }
    });
  }

  /* ─── Statut badge HTML ─── */
  function statutBadgeHtml(statut, statutDisplay) {
    return `<span class="prospect-badge prospect-badge-${statut}">${statutDisplay}</span>`;
  }

  /* ─── Formatage budget ─── */
  function formatBudget(val) {
    if (!val) return '—';
    return parseFloat(val).toLocaleString('fr-FR') + ' €';
  }

  /* ═══════════════════════════════════════════════
     MODAL — CRÉER
  ═══════════════════════════════════════════════ */

  function ouvrirModalCreer() {
    clearErrors('creer');
    ['creer-nom','creer-email','creer-telephone','creer-destinations',
     'creer-budget','creer-notes','creer-date-relance'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.value = '';
    });
    openModal('modalCreer');
  }

  async function sauvegarderProspect() {
    const btn = document.getElementById('btnSauvegarderCreer');
    clearErrors('creer');
    setLoading(btn, true);

    const data = {
      nom_complet:     document.getElementById('creer-nom').value.trim(),
      email:           document.getElementById('creer-email').value.trim(),
      telephone:       document.getElementById('creer-telephone').value.trim(),
      origine:         document.getElementById('creer-origine').value,
      destinations:    document.getElementById('creer-destinations').value.trim(),
      budget_estime:   document.getElementById('creer-budget').value || null,
      statut:          document.getElementById('creer-statut').value,
      date_relance:    document.getElementById('creer-date-relance').value || null,
      notes_initiales: document.getElementById('creer-notes').value.trim(),
    };

    try {
      const res = await apiPost(window.PROSPECTS_URLS.create, data);
      if (res.success) {
        closeModal('modalCreer');
        toast(res.message, 'success');
        insertProspectRow(res.prospect);
      } else {
        if (res.errors) showErrors('creer', res.errors);
        else toast(res.message || 'Erreur lors de la création.', 'error');
      }
    } catch {
      toast('Erreur réseau. Veuillez réessayer.', 'error');
    } finally {
      setLoading(btn, false);
    }
  }

  /* ─── Insérer une ligne dans le tableau ─── */
  function insertProspectRow(p) {
    const tbody = document.getElementById('prospectsTableBody');
    if (!tbody) { window.location.reload(); return; }

    const emptyState = document.querySelector('.dash-empty-state');
    if (emptyState) emptyState.remove();

    const tr = document.createElement('tr');
    tr.className = 'dash-table-row dash-row-new';
    tr.id = `row-${p.id}`;
    tr.dataset.id = p.id;
    tr.innerHTML = buildRowHtml(p);
    tbody.prepend(tr);
    bindRowButtons(tr);
  }

  function buildRowHtml(p) {
    const retardClass = p.relance_en_retard ? 'dash-date-retard' : 'dash-date';
    const relanceWarning = p.relance_en_retard
      ? `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
           <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
         </svg>` : '';

    const relanceHtml = p.date_relance
      ? `<span class="${retardClass}">${relanceWarning}${p.date_relance}</span>`
      : `<span class="dash-empty-val">—</span>`;

    const budgetHtml = p.budget_estime
      ? `<span class="dash-amount">${formatBudget(p.budget_estime)}</span>`
      : `<span class="dash-empty-val">—</span>`;

    const convertBtn = p.statut !== 'converti'
      ? `<button class="dash-action-btn dash-action-convert btn-convertir"
                 data-id="${p.id}"
                 data-nom="${escHtml(p.nom_complet)}"
                 data-email="${escHtml(p.email)}"
                 data-telephone="${escHtml(p.telephone || '')}"
                 data-destinations="${escHtml(p.destinations || '')}"
                 title="Convertir en client">
           <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
             <polyline points="20 6 9 17 4 12"/>
           </svg>
         </button>` : '';

    return `
      <td>
        <div class="dash-table-contact">
          <div class="dash-table-avatar">${p.nom_complet.charAt(0).toUpperCase()}</div>
          <div>
            <div class="dash-table-name">${escHtml(p.nom_complet)}</div>
            <div class="dash-table-sub">${escHtml(p.email)}</div>
          </div>
        </div>
      </td>
      <td><span class="dash-tag">${escHtml(p.origine_display)}</span></td>
      <td><span class="dash-date">${escHtml(p.destinations) || '—'}</span></td>
      <td>${budgetHtml}</td>
      <td>${statutBadgeHtml(p.statut, p.statut_display)}</td>
      <td>${relanceHtml}</td>
      <td>
        <div class="dash-actions">
          <button class="dash-action-btn dash-action-view btn-voir-detail"
                  data-id="${p.id}" title="Voir le détail">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
              <circle cx="12" cy="12" r="3"/>
            </svg>
          </button>
          <button class="dash-action-btn dash-action-edit btn-editer"
                  data-id="${p.id}" title="Modifier">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
            </svg>
          </button>
          ${convertBtn}
          <button class="dash-action-btn dash-action-delete btn-supprimer"
                  data-id="${p.id}" data-nom="${escHtml(p.nom_complet)}" title="Archiver">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="3 6 5 6 21 6"/>
              <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>
            </svg>
          </button>
        </div>
      </td>`;
  }

  function escHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  /* ═══════════════════════════════════════════════
     MODAL — MODIFIER
  ═══════════════════════════════════════════════ */

  async function ouvrirModalModifier(id) {
    closeModal('modalDetail');
    clearErrors('modifier');

    showEl(document.getElementById('modifier-loading'));
    hideEl(document.getElementById('modifier-form'));
    hideEl(document.getElementById('modifier-error'));
    document.getElementById('modifier-id').value = id;
    openModal('modalModifier');

    try {
      const res = await apiGet(window.PROSPECTS_URLS.detail(id));
      if (res.success) {
        const p = res.prospect;
        document.getElementById('modifier-subtitle').textContent = p.nom_complet;
        document.getElementById('modifier-nom').value          = p.nom_complet || '';
        document.getElementById('modifier-email').value        = p.email || '';
        document.getElementById('modifier-telephone').value    = p.telephone || '';
        document.getElementById('modifier-destinations').value = p.destinations || '';
        document.getElementById('modifier-budget').value       = p.budget_estime || '';
        document.getElementById('modifier-date-relance').value = p.date_relance || '';
        document.getElementById('modifier-notes').value        = p.notes_initiales || '';

        const origineSelect = document.getElementById('modifier-origine');
        if (origineSelect) origineSelect.value = p.origine;

        const statutSelect = document.getElementById('modifier-statut');
        if (statutSelect) statutSelect.value = p.statut;

        hideEl(document.getElementById('modifier-loading'));
        showEl(document.getElementById('modifier-form'));
      } else {
        hideEl(document.getElementById('modifier-loading'));
        const errEl = document.getElementById('modifier-error');
        errEl.textContent = res.message || 'Impossible de charger le prospect.';
        showEl(errEl);
      }
    } catch {
      hideEl(document.getElementById('modifier-loading'));
      const errEl = document.getElementById('modifier-error');
      errEl.textContent = 'Erreur réseau. Veuillez réessayer.';
      showEl(errEl);
    }
  }

  async function sauvegarderModification() {
    const btn = document.getElementById('btnSauvegarderModifier');
    const id  = document.getElementById('modifier-id').value;
    clearErrors('modifier');
    setLoading(btn, true);

    const data = {
      nom_complet:     document.getElementById('modifier-nom').value.trim(),
      email:           document.getElementById('modifier-email').value.trim(),
      telephone:       document.getElementById('modifier-telephone').value.trim(),
      origine:         document.getElementById('modifier-origine').value,
      destinations:    document.getElementById('modifier-destinations').value.trim(),
      budget_estime:   document.getElementById('modifier-budget').value || null,
      statut:          document.getElementById('modifier-statut').value,
      date_relance:    document.getElementById('modifier-date-relance').value || null,
      notes_initiales: document.getElementById('modifier-notes').value.trim(),
    };

    try {
      const res = await apiPost(window.PROSPECTS_URLS.update(id), data);
      if (res.success) {
        closeModal('modalModifier');
        toast(res.message, 'success');
        updateProspectRow(res.prospect);
      } else {
        if (res.errors) showErrors('modifier', res.errors);
        else toast(res.message || 'Erreur lors de la modification.', 'error');
      }
    } catch {
      toast('Erreur réseau. Veuillez réessayer.', 'error');
    } finally {
      setLoading(btn, false);
    }
  }

  /* ─── Mettre à jour une ligne existante ─── */
  function updateProspectRow(p) {
    const row = document.getElementById(`row-${p.id}`);
    if (!row) { window.location.reload(); return; }
    row.innerHTML = buildRowHtml(p);
    row.classList.add('dash-row-new');
    setTimeout(() => row.classList.remove('dash-row-new'), 500);
    bindRowButtons(row);
  }

  /* ═══════════════════════════════════════════════
     MODAL — DÉTAIL
  ═══════════════════════════════════════════════ */

  async function ouvrirModalDetail(id) {
    state.currentDetailId = id;

    showEl(document.getElementById('detail-loading'));
    hideEl(document.getElementById('detail-content'));
    hideEl(document.getElementById('detail-error'));
    document.getElementById('journal-entries').innerHTML = '';
    openModal('modalDetail');

    try {
      const res = await apiGet(window.PROSPECTS_URLS.detail(id));
      if (res.success) {
        remplirDetail(res.prospect, res.notes);
        hideEl(document.getElementById('detail-loading'));
        showEl(document.getElementById('detail-content'));
      } else {
        hideEl(document.getElementById('detail-loading'));
        const errEl = document.getElementById('detail-error');
        errEl.textContent = res.message || 'Prospect introuvable.';
        showEl(errEl);
      }
    } catch {
      hideEl(document.getElementById('detail-loading'));
      const errEl = document.getElementById('detail-error');
      errEl.textContent = 'Erreur réseau.';
      showEl(errEl);
    }
  }

  function remplirDetail(p, notes) {
    document.getElementById('detail-titre').textContent      = p.nom_complet;
    document.getElementById('detail-subtitle').textContent   = p.email;
    document.getElementById('detail-avatar').textContent     = p.nom_complet.charAt(0).toUpperCase();
    document.getElementById('detail-nom').textContent        = p.nom_complet;
    document.getElementById('detail-statut-badge').innerHTML = statutBadgeHtml(p.statut, p.statut_display);

    const emailEl = document.getElementById('detail-email');
    emailEl.textContent = p.email;
    emailEl.href        = `mailto:${p.email}`;

    document.getElementById('detail-telephone').textContent       = p.telephone || '—';
    document.getElementById('detail-origine').textContent         = p.origine_display;
    document.getElementById('detail-budget').textContent          = formatBudget(p.budget_estime);
    document.getElementById('detail-destinations').textContent    = p.destinations || '—';
    document.getElementById('detail-notes-initiales').textContent = p.notes_initiales || '—';
    document.getElementById('detail-created').textContent         = p.created_at;

    const relanceEl = document.getElementById('detail-relance');
    if (p.date_relance) {
      relanceEl.textContent = p.date_relance;
      relanceEl.className   = p.relance_en_retard ? 'modal-field-value dash-date-retard' : 'modal-field-value';
    } else {
      relanceEl.textContent = '—';
      relanceEl.className   = 'modal-field-value';
    }

    const btnEdit = document.querySelector('.btn-editer-depuis-detail');
    if (btnEdit) btnEdit.dataset.id = p.id;

    remplirJournal(notes);
  }

  function remplirJournal(notes) {
    const container = document.getElementById('journal-entries');
    if (!notes || notes.length === 0) {
      container.innerHTML = '<div class="modal-journal-empty">Aucune note pour l\'instant.</div>';
      return;
    }
    container.innerHTML = notes.map(n => `
      <div class="modal-note-entry">
        <div class="modal-note-meta">
          <span class="modal-note-type">${escHtml(n.type_action || n.type_action_display || '')}</span>
          <span class="modal-note-author">${escHtml(n.auteur_nom)}</span>
          <span class="modal-note-date">${escHtml(n.created_at)}</span>
        </div>
        <p class="modal-note-content">${escHtml(n.contenu)}</p>
      </div>
    `).join('');
  }

  /* ─── Ajouter une note ─── */
  async function ajouterNote() {
    const btn     = document.getElementById('btnAjouterNote');
    const contenu = document.getElementById('note-contenu').value.trim();
    const type    = document.getElementById('note-type-action').value;

    if (!contenu) {
      toast('Le contenu de la note est obligatoire.', 'warning');
      return;
    }

    setLoading(btn, true);
    try {
      const res = await apiPost(window.PROSPECTS_URLS.addNote(state.currentDetailId), {
        contenu, type_action: type,
      });
      if (res.success) {
        document.getElementById('note-contenu').value = '';
        const container = document.getElementById('journal-entries');
        const emptyMsg  = container.querySelector('.modal-journal-empty');
        if (emptyMsg) emptyMsg.remove();

        const n = res.note;
        const div = document.createElement('div');
        div.className = 'modal-note-entry dash-row-new';
        div.innerHTML = `
          <div class="modal-note-meta">
            <span class="modal-note-type">${escHtml(n.type_action_display)}</span>
            <span class="modal-note-author">${escHtml(n.auteur_nom)}</span>
            <span class="modal-note-date">${escHtml(n.created_at)}</span>
          </div>
          <p class="modal-note-content">${escHtml(n.contenu)}</p>
        `;
        container.prepend(div);
        toast('Note ajoutée.', 'success');
      } else {
        toast(res.message || 'Erreur.', 'error');
      }
    } catch {
      toast('Erreur réseau.', 'error');
    } finally {
      setLoading(btn, false);
    }
  }

  /* ═══════════════════════════════════════════════
     MODAL — SUPPRIMER
  ═══════════════════════════════════════════════ */

  function ouvrirModalSupprimer(id, nom) {
    document.getElementById('supprimer-id').value        = id;
    document.getElementById('supprimer-nom').textContent = nom;
    openModal('modalSupprimer');
  }

  async function confirmerSuppression() {
    const btn = document.getElementById('btnConfirmerSupprimer');
    const id  = document.getElementById('supprimer-id').value;
    setLoading(btn, true);

    try {
      const res = await apiPost(window.PROSPECTS_URLS.delete(id));
      if (res.success) {
        closeModal('modalSupprimer');
        toast(res.message, 'success');
        supprimerLigne(id);
      } else {
        toast(res.message || 'Erreur lors de la suppression.', 'error');
      }
    } catch {
      toast('Erreur réseau.', 'error');
    } finally {
      setLoading(btn, false);
    }
  }

  function supprimerLigne(id) {
    const row = document.getElementById(`row-${id}`);
    if (row) {
      row.style.opacity    = '0';
      row.style.transition = 'opacity 300ms ease';
      setTimeout(() => {
        row.remove();
        const tbody = document.getElementById('prospectsTableBody');
        if (tbody && tbody.querySelectorAll('tr').length === 0) {
          const card = tbody.closest('.dash-card');
          if (card) {
            card.querySelector('table')?.remove();
            const emptyDiv = document.createElement('div');
            emptyDiv.className = 'dash-empty-state';
            emptyDiv.innerHTML = `
              <div class="dash-empty-icon">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                  <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
                  <circle cx="9" cy="7" r="4"/>
                </svg>
              </div>
              <h3 class="dash-empty-title">Aucun prospect</h3>
              <p class="dash-empty-desc">Créez votre premier prospect.</p>
              <button class="dash-empty-cta" id="btnOuvrirCreerEmpty">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                  <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
                </svg>
                Créer un prospect
              </button>
            `;
            card.querySelector('.prospects-table-wrap')?.remove();
            card.appendChild(emptyDiv);
            document.getElementById('btnOuvrirCreerEmpty')
              ?.addEventListener('click', ouvrirModalCreer);
          }
        }
      }, 300);
    }
  }

  /* ═══════════════════════════════════════════════
     MODAL — CONVERTIR EN CLIENT
     Formulaire complet selon cahier des charges :
     adresse, passeport, préférences, agent assigné
  ═══════════════════════════════════════════════ */

  function reinitialiserFormulaireConversion() {
    const champs = [
      'convertir-naissance',
      'convertir-passeport',
      'convertir-expiration',
      'convertir-adresse',
      'convertir-preferences',
    ];
    champs.forEach(id => {
      const el = document.getElementById(id);
      if (el) el.value = '';
    });
    const agentSel = document.getElementById('convertir-agent');
    if (agentSel) agentSel.value = '';

    const errEl = document.getElementById('convertir-error');
    if (errEl) hideEl(errEl);

    clearErrors('convertir');
  }

  function ouvrirModalConvertir(btn) {
    const id           = btn.dataset.id;
    const nom          = btn.dataset.nom;
    const destinations = btn.dataset.destinations || '';

    document.getElementById('convertir-id').value          = id;
    document.getElementById('convertir-nom').textContent   = nom;

    // Pré-remplir les préférences depuis les destinations du prospect
    const prefEl = document.getElementById('convertir-preferences');
    if (prefEl && destinations) prefEl.value = destinations;

    reinitialiserFormulaireConversion();

    // Corriger le subtitle
    const subtitle = document.getElementById('convertir-subtitle');
    if (subtitle) subtitle.textContent = nom;

    openModal('modalConvertir');
  }

  async function confirmerConversion() {
    const btn = document.getElementById('btnConfirmerConvertir');
    const id  = document.getElementById('convertir-id').value;

    clearErrors('convertir');
    const errEl = document.getElementById('convertir-error');
    hideEl(errEl);

    setLoading(btn, true);

    const payload = {
      agent_id:             document.getElementById('convertir-agent')?.value?.trim() || '',
      adresse:              document.getElementById('convertir-adresse')?.value?.trim() || '',
      date_naissance:       document.getElementById('convertir-naissance')?.value || null,
      num_passeport:        document.getElementById('convertir-passeport')?.value?.trim() || '',
      expiration_passeport: document.getElementById('convertir-expiration')?.value || null,
      preferences_voyage:   document.getElementById('convertir-preferences')?.value?.trim() || '',
    };

    try {
      const res = await apiPost(window.PROSPECTS_URLS.convert(id), payload);
      if (res.success) {
        closeModal('modalConvertir');
        toast(res.message, 'success');

        // Mettre à jour la ligne dans le tableau
        const row = document.getElementById(`row-${id}`);
        if (row) {
          row.querySelector('.btn-convertir')?.remove();
          const badge = row.querySelector('.prospect-badge');
          if (badge) {
            badge.className   = 'prospect-badge prospect-badge-converti';
            badge.textContent = 'Converti';
          }
        }
      } else {
        if (res.errors) {
          showErrors('convertir', res.errors);
        }
        errEl.textContent = res.message || 'Erreur lors de la conversion.';
        showEl(errEl);
      }
    } catch {
      errEl.textContent = 'Erreur réseau. Veuillez réessayer.';
      showEl(errEl);
    } finally {
      setLoading(btn, false);
    }
  }

  /* ═══════════════════════════════════════════════
     RECHERCHE EN DIRECT
  ═══════════════════════════════════════════════ */
  let searchTimer = null;
  const searchInput = document.getElementById('searchInput');

  searchInput?.addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      const q = searchInput.value.trim();
      const url = new URL(window.location.href);
      if (q) url.searchParams.set('q', q);
      else   url.searchParams.delete('q');
      url.searchParams.delete('page');
      window.location.href = url.toString();
    }, 500);
  });

  /* ═══════════════════════════════════════════════
     LIAISONS ÉVÉNEMENTS — Boutons du tableau
  ═══════════════════════════════════════════════ */

  function bindRowButtons(container) {
    container.querySelectorAll('.btn-voir-detail').forEach(btn => {
      btn.addEventListener('click', () => ouvrirModalDetail(btn.dataset.id));
    });
    container.querySelectorAll('.btn-editer').forEach(btn => {
      btn.addEventListener('click', () => ouvrirModalModifier(btn.dataset.id));
    });
    container.querySelectorAll('.btn-convertir').forEach(btn => {
      btn.addEventListener('click', () => ouvrirModalConvertir(btn));
    });
    container.querySelectorAll('.btn-supprimer').forEach(btn => {
      btn.addEventListener('click', () => ouvrirModalSupprimer(btn.dataset.id, btn.dataset.nom));
    });
  }

  // Lier tous les boutons existants au chargement
  bindRowButtons(document);

  /* ═══════════════════════════════════════════════
     LIAISONS ÉVÉNEMENTS — Modals
  ═══════════════════════════════════════════════ */

  document.getElementById('btnOuvrirCreer')?.addEventListener('click', ouvrirModalCreer);
  document.getElementById('btnOuvrirCreerEmpty')?.addEventListener('click', ouvrirModalCreer);

  document.getElementById('btnSauvegarderCreer')?.addEventListener('click', sauvegarderProspect);
  document.getElementById('btnAnnulerCreer')?.addEventListener('click', () => closeModal('modalCreer'));

  document.getElementById('btnSauvegarderModifier')?.addEventListener('click', sauvegarderModification);
  document.getElementById('btnAnnulerModifier')?.addEventListener('click', () => closeModal('modalModifier'));

  document.getElementById('btnAjouterNote')?.addEventListener('click', ajouterNote);
  document.querySelector('.btn-editer-depuis-detail')?.addEventListener('click', function () {
    ouvrirModalModifier(this.dataset.id);
  });

  document.getElementById('btnConfirmerSupprimer')?.addEventListener('click', confirmerSuppression);
  document.getElementById('btnAnnulerSupprimer')?.addEventListener('click', () => closeModal('modalSupprimer'));

  document.getElementById('btnConfirmerConvertir')?.addEventListener('click', confirmerConversion);
  document.getElementById('btnAnnulerConvertir')?.addEventListener('click', () => closeModal('modalConvertir'));

  /* ─── Auto-ouverture via URL ?detail=<id> ─── */
  const urlParams = new URLSearchParams(window.location.search);
  const detailId  = urlParams.get('detail');
  if (detailId) {
    ouvrirModalDetail(detailId);
    const cleanUrl = window.location.pathname +
      (urlParams.toString().replace(`detail=${detailId}`, '').replace(/^&|&$/, '') ? '?' : '') +
      urlParams.toString().replace(`detail=${detailId}`, '').replace(/^&|&$/, '');
    window.history.replaceState({}, '', cleanUrl);
  }

})();