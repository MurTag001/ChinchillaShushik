(function () {
  function closeAllPopovers(exceptWrapper) {
    document.querySelectorAll('.share-dm-wrapper').forEach((wrapper) => {
      if (wrapper === exceptWrapper) return;
      const toggleBtn = wrapper.querySelector('.share-dm-toggle');
      const popover = wrapper.querySelector('.share-dm-popover');
      if (popover) popover.hidden = true;
      if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'false');
    });
  }

  document.addEventListener('click', (event) => {
    const toggleBtn = event.target.closest('.share-dm-toggle');
    if (toggleBtn) {
      const wrapper = toggleBtn.closest('.share-dm-wrapper');
      const popover = wrapper ? wrapper.querySelector('.share-dm-popover') : null;
      if (!popover) return;

      const willOpen = popover.hidden;
      closeAllPopovers(wrapper);
      popover.hidden = !willOpen;
      toggleBtn.setAttribute('aria-expanded', String(willOpen));
      return;
    }

    if (!event.target.closest('.share-dm-popover')) {
      closeAllPopovers(null);
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      closeAllPopovers(null);
    }
  });
})();