import { formatLocalDate } from '/static/js/base.js';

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

const csrftoken = getCookie('csrftoken');

const btnLike = document.getElementById('btn-like');
if (btnLike) {
    btnLike.addEventListener('click', () => {
        fetch(btnLike.dataset.url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': btnLike.dataset.csrf || csrftoken
            }
        })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'ok') {
                document.getElementById('likes-count').textContent = data.likes_count;
                document.getElementById('like-icon').textContent = data.liked ? '❤️' : '🤍';
                btnLike.classList.toggle('is-liked', data.liked);
            }
        })
        .catch(err => console.error('Ошибка при постановке лайка:', err));
    });
}

const mainCommentForm = document.getElementById('comment-form');
const commentsList = document.getElementById('comments-list');
const commentsCountEl = document.getElementById('comments-count');

function createCommentElement(data) {
    const thread = document.createElement('div');
    thread.className = 'comment-thread';
    thread.id = `comment-${data.id}`;
    const localDate = formatLocalDate(data.created_at);

    const editUrl = data.edit_url || `/comment/${data.id}/edit/`;
    const deleteUrl = data.delete_url || `/comment/${data.id}/delete/`;

    thread.innerHTML = `
        <div class="comment-item">
            <div class="comment-header">
                <div class="comment-author-info">
                    <a href="${data.author_url}" class="comment-author">${data.author}</a>
                    <time class="comment-date js-local-time" datetime="${data.created_at}">${localDate}</time>
                    <span class="comment-edited-badge js-comment-edited" hidden>(ред.)</span>
                </div>
                <div class="comment-controls">
                    <button type="button"
                            class="comment-action-btn js-comment-edit-btn"
                            data-edit-url="${editUrl}">
                        Изменить
                    </button>
                    <button type="button"
                            class="comment-action-btn comment-action-btn--danger js-comment-delete-btn"
                            data-delete-url="${deleteUrl}">
                        Удалить
                    </button>
                </div>
            </div>
            <p class="comment-text js-comment-text"></p>
            <form class="comment-edit-form js-comment-edit-form" action="${editUrl}" hidden>
                <textarea name="text" class="comment-edit-textarea" rows="3" maxlength="1000" required></textarea>
                <div class="comment-edit-actions">
                    <button type="submit" class="btn-save-mini">Сохранить</button>
                    <button type="button" class="btn-cancel-mini js-comment-edit-cancel">Отмена</button>
                </div>
            </form>
            <button type="button" class="btn-reply js-reply-btn" data-comment-id="${data.id}">Ответить</button>
        </div>
        <div class="comment-replies" id="replies-${data.id}"></div>
    `;

    thread.querySelector('.comment-text').textContent = data.text;
    thread.querySelector('.comment-edit-textarea').value = data.text;
    return thread;
}

function sendComment(text, parentId, submitBtn, onSuccess) {
    if (!mainCommentForm || !commentsList) return;
    submitBtn.disabled = true;

    fetch(mainCommentForm.dataset.url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': mainCommentForm.dataset.csrf || csrftoken
        },
        body: JSON.stringify({ text: text, parent_id: parentId })
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === 'ok') {
            const noMsg = document.getElementById('no-comments-msg');
            if (noMsg) noMsg.remove();

            const newElement = createCommentElement(data);
            if (data.parent_id) {
                const repliesContainer = document.getElementById(`replies-${data.parent_id}`);
                if (repliesContainer) repliesContainer.appendChild(newElement);
            } else {
                commentsList.appendChild(newElement);
            }

            if (commentsCountEl) {
                commentsCountEl.textContent = parseInt(commentsCountEl.textContent, 10) + 1;
            }
            if (onSuccess) onSuccess();
        }
    })
    .catch(err => console.error('Ошибка отправки комментария:', err))
    .finally(() => {
        submitBtn.disabled = false;
    });
}

if (mainCommentForm && commentsList) {
    mainCommentForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const input = document.getElementById('comment-input');
        const submitBtn = mainCommentForm.querySelector('button[type="submit"]');
        const text = input.value.trim();
        if (!text) return;

        sendComment(text, null, submitBtn, () => {
            input.value = '';
        });
    });
}

if (commentsList) {
    commentsList.addEventListener('click', async (event) => {
        const replyBtn = event.target.closest('.js-reply-btn');
        if (replyBtn) {
            const commentId = replyBtn.dataset.commentId;
            const commentItem = replyBtn.closest('.comment-item');

            const existingForm = document.getElementById('active-reply-form');
            if (existingForm) {
                const isSame = existingForm.dataset.parentId === commentId;
                existingForm.remove();
                if (isSame) return;
            }

            const replyForm = document.createElement('form');
            replyForm.id = 'active-reply-form';
            replyForm.className = 'reply-form';
            replyForm.dataset.parentId = commentId;
            replyForm.innerHTML = `
                <textarea rows="2" placeholder="Напишите ответ..." required></textarea>
                <div class="reply-form-actions">
                    <button type="submit" class="btn-save-mini">Отправить ответ</button>
                    <button type="button" class="btn-cancel-mini js-cancel-reply">Отмена</button>
                </div>
            `;

            commentItem.after(replyForm);
            const textarea = replyForm.querySelector('textarea');
            textarea.focus();

            replyForm.querySelector('.js-cancel-reply').addEventListener('click', () => {
                replyForm.remove();
            });

            replyForm.addEventListener('submit', (ev) => {
                ev.preventDefault();
                const text = textarea.value.trim();
                const submitBtn = replyForm.querySelector('button[type="submit"]');
                if (!text) return;

                sendComment(text, commentId, submitBtn, () => {
                    replyForm.remove();
                });
            });
            return;
        }

        const editBtn = event.target.closest('.js-comment-edit-btn');
        if (editBtn) {
            const commentItem = editBtn.closest('.comment-item');
            const textEl = commentItem.querySelector('.js-comment-text');
            const editForm = commentItem.querySelector('.js-comment-edit-form');
            const replyBtnEl = commentItem.querySelector('.js-reply-btn');
            const textarea = editForm.querySelector('textarea');

            textEl.hidden = true;
            editBtn.hidden = true;
            if (replyBtnEl) replyBtnEl.hidden = true;
            editForm.hidden = false;
            textarea.focus();
            textarea.setSelectionRange(textarea.value.length, textarea.value.length);
            return;
        }

        const cancelBtn = event.target.closest('.js-comment-edit-cancel');
        if (cancelBtn) {
            const commentItem = cancelBtn.closest('.comment-item');
            const textEl = commentItem.querySelector('.js-comment-text');
            const editForm = commentItem.querySelector('.js-comment-edit-form');
            const editBtn = commentItem.querySelector('.js-comment-edit-btn');
            const replyBtnEl = commentItem.querySelector('.js-reply-btn');

            editForm.hidden = true;
            textEl.hidden = false;
            if (editBtn) editBtn.hidden = false;
            if (replyBtnEl) replyBtnEl.hidden = false;
            return;
        }

        const deleteBtn = event.target.closest('.js-comment-delete-btn');
        if (deleteBtn) {
            const commentThread = deleteBtn.closest('.comment-thread');
            const commentItem = deleteBtn.closest('.comment-item');
            const hasReplies = commentThread?.querySelector('.comment-replies')?.children.length > 0;

            const confirmMessage = hasReplies
                ? 'Удалить этот комментарий вместе со всеми ответами?'
                : 'Удалить этот комментарий?';

            if (!confirm(confirmMessage)) return;

            const deleteUrl = deleteBtn.dataset.deleteUrl;

            try {
                const response = await fetch(deleteUrl, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrftoken,
                        'X-Requested-With': 'XMLHttpRequest',
                    },
                });

                const data = await response.json();

                if (response.ok && data.status === 'ok') {
                    commentItem.classList.add('comment-item--removing');
                    setTimeout(() => {
                        if (commentThread) {
                            commentThread.remove();
                        } else {
                            commentItem.remove();
                        }

                        if (commentsCountEl && typeof data.total_comments === 'number') {
                            commentsCountEl.textContent = data.total_comments;
                        }
                    }, 250);
                } else {
                    alert(data.message || 'Не удалось удалить комментарий.');
                }
            } catch (error) {
                console.error('Ошибка при удалении комментария:', error);
            }
        }
    });

    commentsList.addEventListener('submit', async (event) => {
        const editForm = event.target.closest('.js-comment-edit-form');
        if (!editForm) return;

        event.preventDefault();

        const commentItem = editForm.closest('.comment-item');
        const textEl = commentItem.querySelector('.js-comment-text');
        const editBtn = commentItem.querySelector('.js-comment-edit-btn');
        const replyBtnEl = commentItem.querySelector('.js-reply-btn');
        const editedBadge = commentItem.querySelector('.js-comment-edited');
        const textarea = editForm.querySelector('textarea');
        const submitBtn = editForm.querySelector('button[type="submit"]');

        const newText = textarea.value.trim();
        if (!newText) return;

        submitBtn.disabled = true;

        try {
            const response = await fetch(editForm.action, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken,
                    'X-Requested-With': 'XMLHttpRequest',
                },
                body: JSON.stringify({ text: newText }),
            });

            const data = await response.json();

            if (response.ok && data.status === 'ok') {
                textEl.textContent = data.text;
                textarea.value = data.text;
                if (editedBadge && data.is_edited) {
                    editedBadge.hidden = false;
                }
                editForm.hidden = true;
                textEl.hidden = false;
                if (editBtn) editBtn.hidden = false;
                if (replyBtnEl) replyBtnEl.hidden = false;
            } else {
                alert(data.message || 'Не удалось сохранить изменения.');
            }
        } catch (error) {
            console.error('Ошибка при редактировании комментария:', error);
        } finally {
            submitBtn.disabled = false;
        }
    });
}
