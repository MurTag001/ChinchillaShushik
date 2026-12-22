import '/static/gallery/js/ajax_search.js';
import './scroll-tools.js';
import './favorites.js';
import './share_dm.js';

export function formatLocalDate(isoString) {
    const date = new Date(isoString);
    if (isNaN(date.getTime())) return isoString;

    const day = String(date.getDate()).padStart(2, '0');
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const year = date.getFullYear();
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');

    return `${day}.${month}.${year} в ${hours}:${minutes}`;
}

export function applyLocalTime(root = document) {
    root.querySelectorAll('.js-local-time').forEach(el => {
        const iso = el.getAttribute('datetime');
        if (iso) {
            el.textContent = formatLocalDate(iso);
        }
    });
}

applyLocalTime();