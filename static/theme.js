/* Shared theme switcher persisted in localStorage */
(function () {
  const KEY = 'docusense_theme';
  const VALID = ['indigo', 'midnight', 'ocean', 'sage'];

  function applyTheme(theme) {
    const chosen = VALID.includes(theme) ? theme : 'indigo';
    document.documentElement.setAttribute('data-theme', chosen);
    document.querySelectorAll('[data-theme-picker]').forEach(sel => {
      if (sel.value !== chosen) sel.value = chosen;
    });
  }

  applyTheme(localStorage.getItem(KEY) || 'indigo');

  document.addEventListener('DOMContentLoaded', () => {
    applyTheme(localStorage.getItem(KEY) || 'indigo');
    document.querySelectorAll('[data-theme-picker]').forEach(sel => {
      sel.addEventListener('change', () => {
        localStorage.setItem(KEY, sel.value);
        applyTheme(sel.value);
      });
    });
  });
})();
