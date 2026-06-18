/**
 * main.js — Global UI interactions
 * Sidebar toggle, dark mode, toast notifications, auto-dismiss alerts
 */

// ── Sidebar ────────────────────────────────────────────────
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  sidebar.classList.toggle('open');
  overlay.classList.toggle('show');
}

function closeSidebar() {
  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('sidebarOverlay').classList.remove('show');
}

// Close sidebar on Escape
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeSidebar();
});


// ── Dark / Light Mode ──────────────────────────────────────
function toggleDarkMode() {
  const body = document.getElementById('app-body');
  const icon = document.getElementById('darkModeIcon');

  if (body.classList.toggle('light-mode')) {
    icon.className = 'fa-solid fa-sun';
    localStorage.setItem('theme', 'light');
  } else {
    icon.className = 'fa-solid fa-moon';
    localStorage.setItem('theme', 'dark');
  }
}

// Apply saved theme on load
(function applySavedTheme() {
  const saved = localStorage.getItem('theme');
  if (saved === 'light') {
    document.getElementById('app-body')?.classList.add('light-mode');
    const icon = document.getElementById('darkModeIcon');
    if (icon) icon.className = 'fa-solid fa-sun';
  }
})();


// ── Auto-dismiss flash alerts after 5 s ───────────────────
document.querySelectorAll('.alert').forEach(alert => {
  setTimeout(() => {
    alert.style.transition = 'opacity 0.4s ease';
    alert.style.opacity    = '0';
    setTimeout(() => alert.remove(), 400);
  }, 5000);
});


// ── Global toast helper ────────────────────────────────────
window.showToast = function(msg, type = 'info', duration = 4000) {
  const colors = {
    success: 'var(--teal)',
    error:   'var(--red)',
    warning: 'var(--amber)',
    info:    'var(--blue)',
  };
  const icons = {
    success: 'fa-circle-check',
    error:   'fa-circle-xmark',
    warning: 'fa-triangle-exclamation',
    info:    'fa-circle-info',
  };

  const toast = document.createElement('div');
  toast.style.cssText = `
    position: fixed;
    bottom: 24px;
    right: 24px;
    background: var(--bg-card);
    border: 1px solid ${colors[type]};
    color: ${colors[type]};
    padding: 12px 20px;
    border-radius: var(--radius-sm);
    font-size: 14px;
    font-weight: 600;
    z-index: 9999;
    animation: slideUp 0.3s ease;
    box-shadow: var(--shadow-card);
    max-width: 360px;
    display: flex;
    align-items: center;
    gap: 10px;
  `;
  toast.innerHTML = `<i class="fa-solid ${icons[type]}"></i> ${msg}`;
  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.transition = 'opacity 0.4s';
    toast.style.opacity    = '0';
    setTimeout(() => toast.remove(), 400);
  }, duration);
};


// ── Confirm-delete shortcut ────────────────────────────────
document.querySelectorAll('[data-confirm]').forEach(el => {
  el.addEventListener('click', e => {
    if (!confirm(el.dataset.confirm)) e.preventDefault();
  });
});


// ── Active nav highlight (fallback) ───────────────────────
document.querySelectorAll('.nav-item').forEach(item => {
  if (item.href && window.location.pathname.startsWith(new URL(item.href).pathname) &&
      new URL(item.href).pathname !== '/') {
    item.classList.add('active');
  }
});
