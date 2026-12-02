
(function () {
  const roleSelect = document.getElementById('role-select');
  const roleLabels = { ADMIN: 'Administrador', STAFF: 'Personal', MEMBER: 'Socio', COACH: 'Entrenador' };

  function applyRole(role) {
    document.body.classList.remove('role-ADMIN', 'role-STAFF', 'role-MEMBER', 'role-COACH');
    document.body.classList.add('role-' + role);

    document.querySelectorAll('[data-roles]').forEach(function (el) {
      const allowed = el.getAttribute('data-roles').split(' ');
      el.hidden = allowed.indexOf(role) === -1;
    });

    const label = document.getElementById('role-label');
    if (label) label.textContent = roleLabels[role] || role;
  }

  if (roleSelect) {
    roleSelect.addEventListener('change', function (e) { applyRole(e.target.value); });
    applyRole(roleSelect.value);
  }

  const menuBtn = document.querySelector('.menu-btn');
  if (menuBtn) {
    menuBtn.addEventListener('click', function () {
      document.body.classList.toggle('nav-open');
    });
  }
})();
