/**
 * user_manager.js
 * Gestion des modals et interactions AJAX — page Utilisateurs (Admin)
 * Suit le même pattern que client_manager.js
 */

/* ═══════════════════════════════════════════════
   INITIALISATION
═══════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  initSearch();
  initDetailButtons();
  initModifierButtons();
  initToggleButtons();
  initResetPwdButtons();
  initCreerForm();
  initModifierForm();
  initToggleForm();
  initResetPwdForm();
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
   ÉTAT COURANT
═══════════════════════════════════════════════ */
let currentUserId = null;

/* ═══════════════════════════════════════════════
   MODAL DÉTAIL
═══════════════════════════════════════════════ */
function initDetailButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-voir-user');
    if (!btn) return;
    ouvrirDetail(btn.dataset.id);
  });
}

async function ouvrirDetail(id) {
  currentUserId = id;
  openModal('modalDetail');

  const loading = document.getElementById('detail-loading');
  const content = document.getElementById('detail-content');
  const errEl   = document.getElementById('detail-error');

  loading.classList.remove('hidden');
  content.classList.add('hidden');
  errEl.classList.add('hidden');

  try {
    const data = await apiGet(window.USERS_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    remplirDetail(data.user);
    loading.classList.add('hidden');
    content.classList.remove('hidden');
  } catch (err) {
    loading.classList.add('hidden');
    errEl.textContent = err.message || 'Impossible de charger les données.';
    errEl.classList.remove('hidden');
  }
}

function remplirDetail(u) {
  const avatar = document.getElementById('detail-avatar');
  const nomEl  = document.getElementById('detail-nom');
  const sub    = document.getElementById('detail-subtitle');

  if (avatar) {
    avatar.textContent = (u.first_name[0] || '?').toUpperCase() + (u.last_name[0] || '').toUpperCase();
    avatar.className = 'modal-detail-avatar user-avatar-' + u.role;
  }
  if (nomEl) nomEl.textContent = u.full_name;
  if (sub)   sub.textContent   = u.email;

  const roleBadge = document.getElementById('detail-role-badge');
  if (roleBadge) {
    roleBadge.innerHTML = `<span class="user-role-badge user-role-badge-${u.role}">${u.role_display}</span>`;
  }

  const statutBadge = document.getElementById('detail-statut-badge');
  if (statutBadge) {
    if (u.is_active) {
      statutBadge.innerHTML = '<span class="user-statut-badge user-statut-actif">Actif</span>';
    } else {
      statutBadge.innerHTML = '<span class="user-statut-badge user-statut-inactif">Inactif</span>';
    }
  }

  setDetailField('detail-email',      u.email,      true);
  setDetailField('detail-telephone',  u.phone || '—');
  setDetailField('detail-joined',     u.date_joined || '—');
  setDetailField('detail-last-login', u.last_login || 'Jamais');
}

function setDetailField(id, value, isLink = false) {
  const el = document.getElementById(id);
  if (!el) return;
  if (isLink) {
    el.textContent = value;
    el.href = `mailto:${value}`;
  } else {
    el.textContent = value;
  }
}

/* ═══════════════════════════════════════════════
   MODAL CRÉER
═══════════════════════════════════════════════ */
function initCreerForm() {
  document.getElementById('btnAnnulerCreer')?.addEventListener('click', () => {
    closeModal('modalCreer');
    resetCreerForm();
  });

  document.getElementById('btnConfirmerCreer')?.addEventListener('click', async () => {
    const btn   = document.getElementById('btnConfirmerCreer');
    const errEl = document.getElementById('creer-error');

    clearCreerErrors();
    errEl.classList.add('hidden');
    btn.disabled = true;
    btn.textContent = 'Création…';

    const payload = {
      first_name: document.getElementById('creer-prenom').value.trim(),
      last_name:  document.getElementById('creer-nom').value.trim(),
      email:      document.getElementById('creer-email').value.trim(),
      phone:      document.getElementById('creer-telephone').value.trim(),
      role:       document.getElementById('creer-role').value,
    };

    try {
      const data = await apiPost(window.USERS_URLS.create, payload);
      if (!data.success) {
        if (data.errors) afficherCreerErrors(data.errors);
        errEl.textContent = data.message || 'Erreur lors de la création.';
        errEl.classList.remove('hidden');
        return;
      }
      closeModal('modalCreer');
      resetCreerForm();
      showToast(data.message || 'Utilisateur créé.', 'success');
      ajouterLigne(data.user);
    } catch (err) {
      errEl.textContent = 'Erreur réseau. Veuillez réessayer.';
      errEl.classList.remove('hidden');
    } finally {
      btn.disabled = false;
      btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <polyline points="20 6 9 17 4 12"/>
        </svg>
        Créer le compte`;
    }
  });
}

function resetCreerForm() {
  ['creer-prenom','creer-nom','creer-email','creer-telephone'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });
  const roleEl = document.getElementById('creer-role');
  if (roleEl) roleEl.value = '';
  clearCreerErrors();
  const errEl = document.getElementById('creer-error');
  if (errEl) errEl.classList.add('hidden');
}

function clearCreerErrors() {
  ['prenom','nom','email','role'].forEach(field => {
    const el = document.getElementById(`err-creer-${field}`);
    if (el) { el.textContent = ''; el.classList.add('hidden'); }
    const input = document.getElementById(`creer-${field}`);
    if (input) input.classList.remove('modal-input-error');
  });
}

function afficherCreerErrors(errors) {
  const map = { first_name: 'prenom', last_name: 'nom', email: 'email', role: 'role' };
  Object.entries(errors).forEach(([key, msg]) => {
    const field = map[key] || key;
    const errEl  = document.getElementById(`err-creer-${field}`);
    const input  = document.getElementById(`creer-${field}`);
    if (errEl) { errEl.textContent = msg; errEl.classList.remove('hidden'); }
    if (input)  input.classList.add('modal-input-error');
  });
}

/* ═══════════════════════════════════════════════
   MODAL MODIFIER
═══════════════════════════════════════════════ */
function initModifierButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-modifier-user');
    if (!btn) return;
    ouvrirModifier(btn.dataset.id);
  });
}

async function ouvrirModifier(id) {
  currentUserId = id;
  openModal('modalModifier');

  const loading = document.getElementById('modifier-loading');
  const form    = document.getElementById('modifier-form');
  const errEl   = document.getElementById('modifier-error');

  loading.classList.remove('hidden');
  form.classList.add('hidden');
  errEl.classList.add('hidden');

  try {
    const data = await apiGet(window.USERS_URLS.detail(id));
    if (!data.success) throw new Error(data.message);
    const u = data.user;

    document.getElementById('modifier-id').value        = u.id;
    document.getElementById('modifier-prenom').value    = u.first_name;
    document.getElementById('modifier-nom').value       = u.last_name;
    document.getElementById('modifier-telephone').value = u.phone || '';
    document.getElementById('modifier-role').value      = u.role;

    const sub = document.getElementById('modifier-subtitle');
    if (sub) sub.textContent = u.full_name;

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
    const id    = document.getElementById('modifier-id').value;
    const btn   = document.getElementById('btnSauvegarderModifier');
    const errEl = document.getElementById('modifier-error');

    clearModifierErrors();
    errEl.classList.add('hidden');
    btn.disabled = true;
    btn.textContent = 'Enregistrement…';

    const payload = {
      first_name: document.getElementById('modifier-prenom').value.trim(),
      last_name:  document.getElementById('modifier-nom').value.trim(),
      phone:      document.getElementById('modifier-telephone').value.trim(),
      role:       document.getElementById('modifier-role').value,
    };

    try {
      const data = await apiPost(window.USERS_URLS.update(id), payload);
      if (!data.success) {
        if (data.errors) afficherModifierErrors(data.errors);
        errEl.textContent = data.message || 'Erreur lors de la mise à jour.';
        errEl.classList.remove('hidden');
        return;
      }
      closeModal('modalModifier');
      showToast(data.message || 'Utilisateur mis à jour.', 'success');
      mettreAJourLigne(data.user);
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

function clearModifierErrors() {
  ['prenom','nom','role'].forEach(field => {
    const el = document.getElementById(`err-modifier-${field}`);
    if (el) { el.textContent = ''; el.classList.add('hidden'); }
  });
}

function afficherModifierErrors(errors) {
  const map = { first_name: 'prenom', last_name: 'nom', role: 'role' };
  Object.entries(errors).forEach(([key, msg]) => {
    const field = map[key] || key;
    const errEl = document.getElementById(`err-modifier-${field}`);
    if (errEl) { errEl.textContent = msg; errEl.classList.remove('hidden'); }
  });
}

/* ═══════════════════════════════════════════════
   MODAL TOGGLE ACTIVATION
═══════════════════════════════════════════════ */
function initToggleButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-toggle-user');
    if (!btn) return;

    const id     = btn.dataset.id;
    const nom    = btn.dataset.nom;
    const actif  = btn.dataset.actif === 'true';

    document.getElementById('toggle-id').value = id;

    const headerIcon    = document.getElementById('toggle-header-icon');
    const titre         = document.getElementById('toggle-titre');
    const subtitle      = document.getElementById('toggle-subtitle');
    const confirmIcon   = document.getElementById('toggle-confirm-icon');
    const confirmText   = document.getElementById('toggle-confirm-text');
    const confirmBtn    = document.getElementById('btnConfirmerToggle');

    if (actif) {
      headerIcon.className  = 'modal-header-icon modal-header-icon-red';
      headerIcon.innerHTML  = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>`;
      titre.textContent     = 'Désactiver le compte';
      subtitle.textContent  = 'L\'utilisateur ne pourra plus se connecter';
      confirmIcon.className = 'modal-confirm-icon modal-confirm-icon-red';
      confirmIcon.innerHTML = `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>`;
      confirmText.innerHTML = `Désactiver le compte de <strong>${nom}</strong> ? Il ne pourra plus se connecter jusqu'à réactivation.`;
      confirmBtn.className  = 'modal-btn-danger';
      confirmBtn.textContent = 'Désactiver';
    } else {
      headerIcon.className  = 'modal-header-icon modal-header-icon-green';
      headerIcon.innerHTML  = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>`;
      titre.textContent     = 'Activer le compte';
      subtitle.textContent  = 'L\'utilisateur pourra à nouveau se connecter';
      confirmIcon.className = 'modal-confirm-icon modal-confirm-icon-green';
      confirmIcon.innerHTML = `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><polyline points="20 6 9 17 4 12"/></svg>`;
      confirmText.innerHTML = `Activer le compte de <strong>${nom}</strong> ?`;
      confirmBtn.className  = 'modal-btn-primary';
      confirmBtn.textContent = 'Activer';
    }

    openModal('modalToggle');
  });
}

function initToggleForm() {
  document.getElementById('btnAnnulerToggle')?.addEventListener('click', () => closeModal('modalToggle'));

  document.getElementById('btnConfirmerToggle')?.addEventListener('click', async () => {
    const id  = document.getElementById('toggle-id').value;
    const btn = document.getElementById('btnConfirmerToggle');

    btn.disabled = true;
    const origText = btn.textContent;
    btn.textContent = 'Traitement…';

    try {
      const data = await apiPost(window.USERS_URLS.toggle(id), {});
      if (!data.success) {
        showToast(data.message || 'Erreur.', 'error');
        return;
      }
      closeModal('modalToggle');
      showToast(data.message || 'Statut mis à jour.', 'success');
      mettreAJourLigne(data.user);
    } catch (err) {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = origText;
    }
  });
}

/* ═══════════════════════════════════════════════
   MODAL RESET MOT DE PASSE
═══════════════════════════════════════════════ */
function initResetPwdButtons() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-reset-pwd');
    if (!btn) return;
    document.getElementById('reset-id').value = btn.dataset.id;
    document.getElementById('reset-nom').textContent = btn.dataset.nom;
    openModal('modalResetPwd');
  });
}

function initResetPwdForm() {
  document.getElementById('btnAnnulerReset')?.addEventListener('click', () => closeModal('modalResetPwd'));

  document.getElementById('btnConfirmerReset')?.addEventListener('click', async () => {
    const id  = document.getElementById('reset-id').value;
    const btn = document.getElementById('btnConfirmerReset');

    btn.disabled = true;
    btn.textContent = 'Envoi…';

    try {
      const data = await apiPost(window.USERS_URLS.reset_pwd(id), {});
      if (!data.success) {
        showToast(data.message || 'Erreur.', 'error');
        return;
      }
      closeModal('modalResetPwd');
      showToast(data.message || 'Mot de passe réinitialisé.', 'success');
    } catch (err) {
      showToast('Erreur réseau.', 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = `
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
          <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
        </svg>
        Réinitialiser`;
    }
  });
}

/* ═══════════════════════════════════════════════
   MISE À JOUR DE LA LIGNE DU TABLEAU
═══════════════════════════════════════════════ */
function mettreAJourLigne(u) {
  const row = document.getElementById(`row-${u.id}`);
  if (!row) return;

  // Nom + email
  const nameEl = row.querySelector('.dash-table-name');
  const subEl  = row.querySelector('.dash-table-sub');
  if (nameEl) nameEl.textContent = u.full_name;
  if (subEl)  subEl.textContent  = u.email;

  // Avatar initiales
  const avatarEl = row.querySelector('.dash-table-avatar');
  if (avatarEl) {
    avatarEl.textContent  = (u.first_name[0] || '').toUpperCase() + (u.last_name[0] || '').toUpperCase();
    avatarEl.className    = `dash-table-avatar user-avatar-${u.role}`;
  }

  // Badge rôle
  const roleBadge = row.querySelector('.user-role-badge');
  if (roleBadge) {
    roleBadge.className   = `user-role-badge user-role-badge-${u.role}`;
    roleBadge.textContent = u.role_display;
  }

  // Badge statut
  const statutBadge = row.querySelector('.user-statut-badge');
  if (statutBadge) {
    if (u.is_active) {
      statutBadge.className   = 'user-statut-badge user-statut-actif';
      statutBadge.textContent = 'Actif';
    } else {
      statutBadge.className   = 'user-statut-badge user-statut-inactif';
      statutBadge.textContent = 'Inactif';
    }
  }

  // Classe sur la ligne
  if (u.is_active) row.classList.remove('user-row-inactive');
  else             row.classList.add('user-row-inactive');

  // Bouton toggle
  const toggleBtn = row.querySelector('.btn-toggle-user');
  if (toggleBtn) {
    toggleBtn.dataset.actif = u.is_active ? 'true' : 'false';
    if (u.is_active) {
      toggleBtn.className = 'dash-action-btn dash-action-delete btn-toggle-user';
      toggleBtn.title     = 'Désactiver';
      toggleBtn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>`;
    } else {
      toggleBtn.className = 'dash-action-btn dash-action-convert btn-toggle-user';
      toggleBtn.title     = 'Activer';
      toggleBtn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>`;
    }
  }
}

/* ═══════════════════════════════════════════════
   AJOUT D'UNE NOUVELLE LIGNE
═══════════════════════════════════════════════ */
function ajouterLigne(u) {
  const tbody = document.getElementById('usersTableBody');
  if (!tbody) { window.location.reload(); return; }

  const tr = document.createElement('tr');
  tr.className = 'dash-table-row dash-row-new';
  tr.id        = `row-${u.id}`;
  tr.dataset.id = u.id;

  tr.innerHTML = `
    <td>
      <div class="dash-table-contact">
        <div class="dash-table-avatar user-avatar-${u.role}">
          ${(u.first_name[0] || '').toUpperCase()}${(u.last_name[0] || '').toUpperCase()}
        </div>
        <div>
          <div class="dash-table-name">${u.full_name}</div>
          <div class="dash-table-sub">${u.email}</div>
        </div>
      </div>
    </td>
    <td><span class="user-role-badge user-role-badge-${u.role}">${u.role_display}</span></td>
    <td><span class="dash-date">${u.phone || '—'}</span></td>
    <td><span class="dash-empty-val">Jamais connecté</span></td>
    <td><span class="user-statut-badge user-statut-actif">Actif</span></td>
    <td>
      <div class="dash-actions">
        <button class="dash-action-btn dash-action-view btn-voir-user" data-id="${u.id}" title="Voir">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>
          </svg>
        </button>
        <button class="dash-action-btn dash-action-edit btn-modifier-user" data-id="${u.id}" title="Modifier">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
          </svg>
        </button>
        <button class="dash-action-btn btn-reset-pwd" data-id="${u.id}" data-nom="${u.full_name}" title="Reset MDP">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>
          </svg>
        </button>
        <button class="dash-action-btn dash-action-delete btn-toggle-user"
                data-id="${u.id}" data-nom="${u.full_name}" data-actif="true" title="Désactiver">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/>
          </svg>
        </button>
      </div>
    </td>
  `;
  tbody.prepend(tr);
}