document.addEventListener('DOMContentLoaded', function() {
    const refreshBtn = document.getElementById('refresh-random-btn');
    const card = document.getElementById('random-photo');
    
    if (!refreshBtn || !card) return;

    refreshBtn.addEventListener('click', function(e) {
        e.preventDefault();
        
        const currentId = card.dataset.photoId;
        const baseUrl = card.dataset.apiUrl;
        const url = `${baseUrl}?exclude=${currentId}`;
        
        refreshBtn.style.opacity = '0.5';

        fetch(url)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Ошибка сети: ' + response.status);
                }
                return response.json();
            })
            .then(data => {
                if (data.error) return;
                
                document.getElementById('random-photo-img').src = data.image_url;
                document.getElementById('random-photo-title').textContent = data.title;
                document.getElementById('random-photo-album').textContent = 'Альбом: ' + data.album_title;
                document.getElementById('random-photo-link').href = data.url;
                card.dataset.photoId = data.id;
            })
            .catch(err => console.error('Ошибка загрузки фото:', err))
            .finally(() => {
                refreshBtn.style.opacity = '1';
            });
    });
});