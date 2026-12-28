(() => {
  const field = document.querySelector('.snippet input');
  const canonical = document.querySelector('link[rel="canonical"]').href;
  const status = document.querySelector('.tools [role="status"]');
  field.addEventListener('click', () => field.select());
  for (const button of document.querySelectorAll('[data-copy]')) {
    button.hidden = false;
    button.addEventListener('click', async () => {
      const badge = button.dataset.copy === 'badge';
      status.textContent = '';
      try {
        await navigator.clipboard.writeText(badge ? field.value : canonical);
        status.textContent = badge ? 'Badge copied. Paste it into your README.' : 'Link copied.';
      } catch {
        if (badge) {
          field.focus();
          field.select();
        }
        status.textContent = badge ? 'Copy the selected Markdown.' : 'Copy the page URL from the address bar.';
      }
    });
  }
})();
