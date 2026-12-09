import { formatLocalDate } from '/static/js/base.js';

const btnLike = document.getElementById('btn-like');
if (btnLike) {
    btnLike.addEventListener('click', () => {
        fetch(btnLike.dataset.url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': btnLike.dataset.csrf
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

function createCommentElement(data) {
    const thread = document.createElement('div');
    thread.className = 'comment-thread';
    thread.id = `comment-${data.id}`;
    const localDate = formatLocalDate(data.created_at);

    thread.innerHTML = `
        <div class="comment-item">
            <div class="comment-header">
                <a href="${data.author_url}" class="comment-author">${data.author}</a>
                <time class="comment-date js-local-time" datetime="${data.created_at}">${localDate}</time>
            </div>
            <p class="comment-text"></p>
            <button type="button" class="btn-reply js-reply-btn" data-comment-id="${data.id}">Ответить</button>
        </div>
        <div class="comment-replies" id="replies-${data.id}"></div>
    `;
    thread.querySelector('.comment-text').textContent = data.text;
    return thread;
}

function sendComment(text, parentId, submitBtn, onSuccess) {
    if (!mainCommentForm || !commentsList) return;
    submitBtn.disabled = true;

    fetch(mainCommentForm.dataset.url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': mainCommentForm.dataset.csrf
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

            const countSpan = document.getElementById('comments-count');
            countSpan.textContent = parseInt(countSpan.textContent, 10) + 1;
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

    commentsList.addEventListener('click', (e) => {
        const replyBtn = e.target.closest('.js-reply-btn');
        if (!replyBtn) return;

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
    });
}