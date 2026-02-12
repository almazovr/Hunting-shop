// Показать/скрыть детали заказа
function toggleOrderDetails(orderId) {
    const details = document.getElementById(`order-details-${orderId}`);
    const button = event.currentTarget;

    if (details.style.display === 'none' || details.style.display === '') {
        details.style.display = 'block';
        button.classList.add('active');
        button.querySelector('.toggle-icon').textContent = '▲';
    } else {
        details.style.display = 'none';
        button.classList.remove('active');
        button.querySelector('.toggle-icon').textContent = '▼';
    }
}

// Скачать заказ в формате текста
function downloadOrder(orderId) {
    const orderCard = document.querySelector(`#order-details-${orderId}`).closest('.order-card');
    const orderNumber = orderCard.querySelector('.order-number .number').textContent;
    const orderDate = orderCard.querySelector('.order-date').textContent;
    const orderStatus = orderCard.querySelector('.status-badge').textContent;
    const orderTotal = orderCard.querySelector('.summary-value strong').textContent;

    let content = `ЗАКАЗ №${orderNumber}\n`;
    content += `Дата: ${orderDate}\n`;
    content += `Статус: ${orderStatus}\n`;
    content += `Сумма: ${orderTotal}\n\n`;
    content += `Товары:\n`;
    content += `═══════════════════════════════════\n\n`;

    const items = orderCard.querySelectorAll('.item-card');
    items.forEach((item, index) => {
        const name = item.querySelector('.item-name').textContent;
        const brand = item.querySelector('.item-brand').textContent;
        const quantity = item.querySelector('.item-meta span').textContent.split(':')[1].trim();
        const price = item.querySelector('.item-price').textContent;

        content += `${index + 1}. ${name}\n`;
        content += `   Бренд: ${brand}\n`;
        content += `   ${quantity}\n`;
        content += `   Цена: ${price}\n\n`;
    });

    content += `═══════════════════════════════════\n`;
    content += `Итого: ${orderTotal}\n\n`;
    content += `Спасибо за покупку в СТАЛЬНОЙ КЛЕШНЕ!`;

    // Создаем и скачиваем файл
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `заказ_${orderNumber}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}