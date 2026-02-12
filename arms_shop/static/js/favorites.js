document.addEventListener('click', function(e) {
    const heart = e.target.closest('.favorite');
    if (!heart) return;

    e.preventDefault();
    e.stopPropagation();

    const productId = heart.dataset.productId?.trim();

    // Проверка наличия product_id
    if (!productId || productId === 'undefined' || productId === 'null' || productId === '') {
        console.error('❌ ОШИБКА: data-product-id отсутствует!');
        alert('Ошибка: не удалось определить товар');
        return;
    }

    // Если пользователь не авторизован - показываем модальное окно
    if (!window.isUserAuthenticated) {
        const authModal = document.getElementById('authModal');
        if (authModal) {
            authModal.style.display = 'flex';
        } else {
            alert('Пожалуйста, войдите в систему');
        }
        return;
    }

    const svgPath = heart.querySelector('svg path');
    const isCurrentlyFavorite = heart.hasAttribute('data-initial-favorite');

    fetch(window.toggleFavoriteUrl, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': window.csrftoken
        },
        body: JSON.stringify({
            product_id: parseInt(productId) || productId
        })
    })
    .then(response => {
        if (!response.ok) throw new Error('HTTP error! status: ' + response.status);
        return response.json();
    })
    .then(data => {
        if (data.success) {
            if (data.action === 'added') {
                svgPath.setAttribute('fill', '#e53935');
                svgPath.setAttribute('stroke', '#e53935');
                heart.setAttribute('data-initial-favorite', 'true');
                updateFavoriteCounter('add');
            } else if (data.action === 'removed') {
                svgPath.setAttribute('fill', 'none');
                svgPath.setAttribute('stroke', '#666');
                heart.removeAttribute('data-initial-favorite');
                updateFavoriteCounter('remove');
            }
            showNotification(data.message, 'success');
        } else {
            showNotification('Ошибка: ' + (data.error || 'Неизвестная ошибка'), 'error');
        }
    })
    .catch(error => {
        console.error('💥 Ошибка запроса:', error);
        showNotification('Произошла ошибка при работе с избранным', 'error');
    });
});

// Функция обновления счетчика избранного
function updateFavoriteCounter(action) {
    const counter = document.getElementById('favorite-counter');
    if (!counter) return;

    const currentCount = parseInt(counter.textContent) || 0;
    counter.textContent = action === 'add' ?
        currentCount + 1 :
        Math.max(0, currentCount - 1);

    // Анимация
    counter.style.transform = 'scale(1.3)';
    setTimeout(() => counter.style.transform = 'scale(1)', 300);
}

// Функция показа уведомлений
function showNotification(message, type = 'success') {
    // Удаляем старые уведомления
    document.querySelectorAll('.notification').forEach(el => {
        el.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => el.remove(), 300);
    });

    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed; top: 20px; right: 20px;
        padding: 15px 25px; border-radius: 8px;
        background: ${type === 'success' ? '#4CAF50' : '#f44336'};
        color: white; z-index: 10000; font-size: 16px;
        animation: slideIn 0.3s ease; max-width: 350px;
    `;
    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            if (notification.parentNode) notification.remove();
        }, 300);
    }, 3000);

    // Клик для закрытия
    notification.addEventListener('click', function() {
        this.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            if (this.parentNode) this.remove();
        }, 300);
    });
}