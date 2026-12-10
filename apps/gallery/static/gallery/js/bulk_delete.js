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

const toggleBtn = document.getElementById('btn-toggle-select-mode');
const bulkBar = document.getElementById('bulk-actions-bar');
const countEl = document.getElementById('selected-photos-count');
const selectAllBtn = document.getElementById('btn-select-all');
const bulkDeleteBtn = document.getElementById('btn-bulk-delete');
const cancelBtn = document.getElementById('btn-cancel-select');

if (toggleBtn && bulkBar) {
    let isSelectMode = false;
    const selectedIds = new Set();
    const csrftoken = getCookie('csrftoken');

    function getPhotoCards() {
        return Array.from(document.querySelectorAll('.photo-card[data-photo-id]'));
    }

    function updateToolbar() {
        countEl.textContent = selectedIds.size;
        bulkDeleteBtn.disabled = selectedIds.size === 0;

        const cards = getPhotoCards();
        const allSelected = cards.length > 0 && cards.every(card => selectedIds.has(card.dataset.photoId));
        selectAllBtn.textContent = allSelected ? 'Снять выделение' : 'Выбрать все';
    }

    function enterSelectMode() {
        isSelectMode = true;
        document.body.classList.add('is-select-mode');
        bulkBar.hidden = false;
        toggleBtn.hidden = true;
        updateToolbar();
    }

    function exitSelectMode() {
        isSelectMode = false;
        selectedIds.clear();
        document.body.classList.remove('is-select-mode');
        bulkBar.hidden = true;
        toggleBtn.hidden = false;

        getPhotoCards().forEach(card => card.classList.remove('is-selected'));
        updateToolbar();
    }

    toggleBtn.addEventListener('click', enterSelectMode);
    cancelBtn.addEventListener('click', exitSelectMode);

    document.addEventListener('click', (event) => {
        if (!isSelectMode) return;

        const card = event.target.closest('.photo-card[data-photo-id]');
        if (!card) return;

        event.preventDefault();
        const photoId = card.dataset.photoId;

        if (selectedIds.has(photoId)) {
            selectedIds.delete(photoId);
            card.classList.remove('is-selected');
        } else {
            selectedIds.add(photoId);
            card.classList.add('is-selected');
        }
        updateToolbar();
    });

    selectAllBtn.addEventListener('click', () => {
        const cards = getPhotoCards();
        const allSelected = cards.length > 0 && cards.every(card => selectedIds.has(card.dataset.photoId));

        if (allSelected) {
            cards.forEach(card => {
                selectedIds.delete(card.dataset.photoId);
                card.classList.remove('is-selected');
            });
        } else {
            cards.forEach(card => {
                selectedIds.add(card.dataset.photoId);
                card.classList.add('is-selected');
            });
        }
        updateToolbar();
    });

    bulkDeleteBtn.addEventListener('click', async () => {
        if (selectedIds.size === 0) return;

        const confirmText = `Удалить выбранные фотографии (${selectedIds.size} шт.)? Это действие нельзя отменить.`;
        if (!confirm(confirmText)) return;

        bulkDeleteBtn.disabled = true;

        try {
            const response = await fetch(bulkBar.dataset.deleteUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken,
                    'X-Requested-With': 'XMLHttpRequest',
                },
                body: JSON.stringify({ photo_ids: Array.from(selectedIds) }),
            });

            const data = await response.json();

            if (response.ok && data.status === 'ok') {
                selectedIds.forEach(id => {
                    const card = document.querySelector(`.photo-card[data-photo-id="${id}"]`);
                    if (card) card.remove();
                });

                exitSelectMode();

                const grid = document.getElementById('photo-grid');
                if (grid && grid.querySelectorAll('.photo-card').length === 0) {
                    grid.innerHTML = '<p class="gallery-empty">В этом альбоме пока нет фотографий.</p>';
                    toggleBtn.remove();
                }
            } else {
                alert(data.message || 'Не удалось удалить выбранные фотографии.');
                bulkDeleteBtn.disabled = false;
            }
        } catch (error) {
            console.error('Ошибка при массовом удалении фотографий:', error);
            bulkDeleteBtn.disabled = false;
        }
    });
}