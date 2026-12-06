// DumpSight AI shared UI behaviour: theme toggle, mobile sidebar, toasts.
(function () {
  var root = document.documentElement;

  var themeBtn = document.getElementById('theme-toggle');
  function syncIcon() {
    if (!themeBtn) return;
    themeBtn.querySelector('.material-symbols-outlined').textContent =
      root.classList.contains('dark') ? 'light_mode' : 'dark_mode';
  }
  syncIcon();
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      root.classList.toggle('dark');
      try { localStorage.setItem('ecoscan-theme', root.classList.contains('dark') ? 'dark' : 'light'); } catch (e) {}
      syncIcon();
      document.dispatchEvent(new CustomEvent('ecoscan:theme'));
    });
  }

  var sidebar = document.getElementById('app-sidebar');
  var backdrop = document.getElementById('sidebar-backdrop');
  function openSidebar() { sidebar.classList.remove('-translate-x-full'); backdrop.classList.remove('hidden'); }
  function closeSidebar() { sidebar.classList.add('-translate-x-full'); backdrop.classList.add('hidden'); }
  var openBtn = document.getElementById('sidebar-open');
  var closeBtn = document.getElementById('sidebar-close');
  if (openBtn) openBtn.addEventListener('click', openSidebar);
  if (closeBtn) closeBtn.addEventListener('click', closeSidebar);
  if (backdrop) backdrop.addEventListener('click', closeSidebar);

  // Auto-dismiss flash messages.
  document.querySelectorAll('[data-toast]').forEach(function (el) {
    setTimeout(function () { el.style.opacity = '0'; setTimeout(function () { el.remove(); }, 250); }, 4000);
    var x = el.querySelector('[data-toast-close]');
    if (x) x.addEventListener('click', function () { el.remove(); });
  });
})();
