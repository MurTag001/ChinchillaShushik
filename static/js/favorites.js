function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener('click', async (event) => {
    const favBtn = event.target.closest('.js-favorite-btn');
    if (!favBtn) return;

    favBtn.disabled = true;

    try {
        const response = await fetch(favBtn.dataset.url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'X-Requested-With': 'XMLHttpRequest',
            },
        });

        const data = await response.json();

        if (response.ok && data.status === 'ok') {
            favBtn.classList.toggle('is-favorited', data.is_favorited);
            const iconEl = favBtn.querySelector('.js-fav-icon');
            const textEl = favBtn.querySelector('.js-fav-text');

            if (iconEl) iconEl.textContent = data.is_favorited ? '⭐' : '☆';
            if (textEl) textEl.textContent = data.is_favorited ? 'В избранном' : 'В избранное';
        }
    } catch (error) {
        console.error('Ошибка при обновлении избранного:', error);
    } finally {
        favBtn.disabled = false;
    }
});


const tabButtons = document.querySelectorAll('.favorites-tab-btn');
const tabPanels = document.querySelectorAll('.favorites-tab-panel');

if (tabButtons.length > 0 && tabPanels.length > 0) {
    function activateTab(tabName) {
        tabButtons.forEach((btn) => {
            const isSelected = btn.dataset.tab === tabName;
            btn.classList.toggle('is-active', isSelected);
            btn.setAttribute('aria-selected', isSelected ? 'true' : 'false');
        });

        tabPanels.forEach((panel) => {
            const isTarget = panel.id === `tab-${tabName}`;
            panel.hidden = !isTarget;
            panel.classList.toggle('is-active', isTarget);
        });
    }

    tabButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            const tabName = btn.dataset.tab;
            activateTab(tabName);
            history.replaceState(null, '', `#${tabName}`);
        });
    });

    const initialHash = window.location.hash.replace('#', '');
    if (initialHash === 'photos' || initialHash === 'albums') {
        activateTab(initialHash);
    }
}