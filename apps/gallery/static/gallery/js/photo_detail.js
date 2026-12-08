document.addEventListener('DOMContentLoaded', function() {
    const wrapper = document.querySelector('.title-edit-wrapper');
    if (!wrapper) return;

    const displayBlock = document.getElementById('title-display-block');
    const editBlock = document.getElementById('title-edit-block');
    const titleText = document.getElementById('photo-title-text');
    const titleInput = document.getElementById('photo-title-input');
    
    const btnStart = document.getElementById('btn-start-edit');
    const btnSave = document.getElementById('btn-save-title');
    const btnCancel = document.getElementById('btn-cancel-edit');

    if (!btnStart || !btnSave || !btnCancel) return;

    const updateUrl = wrapper.dataset.updateUrl;
    const csrfToken = wrapper.dataset.csrf;

    btnStart.addEventListener('click', () => {
        displayBlock.style.display = 'none';
        editBlock.style.display = 'block';
        titleInput.focus();
    });

    btnCancel.addEventListener('click', () => {
        editBlock.style.display = 'none';
        displayBlock.style.display = 'flex';
        titleInput.value = titleText.textContent === 'Без названия' ? '' : titleText.textContent;
    });

    btnSave.addEventListener('click', () => {
        const newTitle = titleInput.value;
        btnSave.disabled = true;

        fetch(updateUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify({ title: newTitle })
        })
        .then(response => {
            if (!response.ok) throw new Error('Ошибка сети');
            return response.json();
        })
        .then(data => {
            if (data.status === 'ok') {
                titleText.textContent = data.title;
                editBlock.style.display = 'none';
                displayBlock.style.display = 'flex';
            }
        })
        .catch(error => {
            alert('Не удалось сохранить название');
        })
        .finally(() => {
            btnSave.disabled = false;
        });
    });

    titleInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') btnSave.click();
        if (e.key === 'Escape') btnCancel.click();
    });
});