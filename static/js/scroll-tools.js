document.addEventListener('DOMContentLoaded', () => {
    const scrollTopBtn = document.getElementById('btn-scroll-top');

    if (scrollTopBtn) {
        window.addEventListener('scroll', () => {
            const isVisible = window.scrollY > 300;
            scrollTopBtn.hidden = !isVisible;
            scrollTopBtn.classList.toggle('show', isVisible);
        }, { passive: true });

        scrollTopBtn.addEventListener('click', () => {
            window.scrollTo({
                top: 0,
                behavior: 'smooth',
            });
        });
    }

    const sentinel = document.getElementById('infinite-scroll-sentinel');

    if (sentinel) {
        const loader = sentinel.querySelector('.scroll-loader');
        let isLoading = false;

        async function loadMoreItems() {
            if (isLoading || sentinel.dataset.hasNext !== 'true') return;

            const nextPage = sentinel.dataset.nextPage;
            if (!nextPage) return;

            isLoading = true;
            if (loader) loader.hidden = false;

            try {
                const url = new URL(window.location.href);
                url.searchParams.set('page', nextPage);
                url.searchParams.set('append', '1');

                const response = await fetch(url.toString(), {
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                    },
                });

                if (!response.ok) throw new Error('Ошибка сети при подгрузке');

                const data = await response.json();
                const tempContainer = document.createElement('div');
                tempContainer.innerHTML = data.html;

                const newCards = tempContainer.querySelectorAll('.grid > *');
                const currentGrid = document.querySelector('.grid');

                if (currentGrid && newCards.length > 0) {
                    newCards.forEach(card => {
                        card.classList.remove('is-selected');
                        currentGrid.appendChild(card);
                    });
                }

                sentinel.dataset.hasNext = data.has_next ? 'true' : 'false';
                sentinel.dataset.nextPage = data.next_page || '';
            } catch (error) {
                console.error('Ошибка бесконечного скролла:', error);
            } finally {
                isLoading = false;
                if (loader) loader.hidden = true;
            }
        }

        const observer = new IntersectionObserver(
            (entries) => {
                if (entries[0].isIntersecting) {
                    loadMoreItems();
                }
            },
            { rootMargin: '200px' }
        );

        observer.observe(sentinel);
    }
});
