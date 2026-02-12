document.addEventListener('DOMContentLoaded', function() {
    const phoneInput = document.getElementById('phone-input');
    const phoneError = document.getElementById('phone-error');

    // Форматируем номер на основе чистых цифр
    function formatPhone(digits) {
        if (!digits) return '';

        // Если начинается с 8 → заменяем на 7
        if (digits.startsWith('8')) {
            digits = '7' + digits.substring(1);
        }

        // Ограничиваем до 11 цифр
        digits = digits.slice(0, 11);

        let formatted = '+';
        if (digits.length >= 1) {
            formatted += digits[0];
            if (digits.length >= 2) {
                formatted += ' (' + digits.substring(1, 4);
                if (digits.length >= 4) {
                    formatted += ') ' + digits.substring(4, 7);
                    if (digits.length >= 7) {
                        formatted += '-' + digits.substring(7, 9);
                        if (digits.length >= 9) {
                            formatted += '-' + digits.substring(9, 11);
                        }
                    }
                }
            }
        }
        return formatted;
    }

    // Функция для определения позиции курсора после форматирования
    function getNewCursorPosition(oldValue, newValue, oldCursorPos, isBackspace = false) {
        // Если курсор в конце старого значения, ставим его в конец нового
        if (oldCursorPos >= oldValue.length) {
            return newValue.length;
        }

        // Если нажали Backspace и курсор стоит после форматирующего символа
        if (isBackspace && oldCursorPos > 0) {
            const charBeforeCursor = oldValue[oldCursorPos - 1];
            if (!/\d/.test(charBeforeCursor)) {
                // Пытаемся найти позицию цифры перед форматирующим символом
                let searchPos = oldCursorPos - 2;
                while (searchPos >= 0 && !/\d/.test(oldValue[searchPos])) {
                    searchPos--;
                }
                if (searchPos >= 0) {
                    oldCursorPos = searchPos + 1;
                }
            }
        }

        // Ищем ближайшую цифру перед позицией курсора
        let digitsBeforeCursor = 0;
        for (let i = 0; i < oldCursorPos; i++) {
            if (/\d/.test(oldValue[i])) {
                digitsBeforeCursor++;
            }
        }

        // Ищем позицию в новом значении, соответствующую этой цифре
        let currentDigits = 0;
        for (let i = 0; i < newValue.length; i++) {
            if (/\d/.test(newValue[i])) {
                currentDigits++;
                if (currentDigits === digitsBeforeCursor) {
                    return i + 1; // Позиция после этой цифры
                }
            }
        }

        // Если не нашли, возвращаем конец
        return newValue.length;
    }

    // Обработка ввода цифр
    phoneInput.addEventListener('input', function(e) {
        const input = e.target;
        const value = input.value;
        const digits = value.replace(/[^\d]/g, '');

        // Если ввод не цифра (например, вставка), игнорируем
        if (e.inputType && e.inputType.includes('insert') && !/\d/.test(e.data || '')) {
            e.preventDefault();
            return;
        }

        const formatted = formatPhone(digits);

        // Сохраняем позицию курсора ДО изменения
        const start = input.selectionStart;

        // Устанавливаем новое значение
        input.value = formatted;

        // Восстанавливаем позицию курсора
        setTimeout(() => {
            const newCursorPos = getNewCursorPosition(value, formatted, start);
            input.setSelectionRange(newCursorPos, newCursorPos);
            // Скрываем ошибку при вводе
            phoneError.style.display = 'none';
            input.classList.remove('error');
        }, 0);
    });

    // Обработка Backspace и других клавиш
    phoneInput.addEventListener('keydown', function(e) {
        // Разрешаем Delete и другие управляющие клавиши
        if (e.key === 'Delete' ||
            e.key === 'ArrowLeft' || e.key === 'ArrowRight' ||
            e.key === 'ArrowUp' || e.key === 'ArrowDown' ||
            e.key === 'Home' || e.key === 'End' ||
            e.key === 'Tab' || e.ctrlKey || e.metaKey ||
            e.key === 'Enter' || e.key === 'Escape') {
            return true;
        }

        // Разрешаем только цифры
        if (e.key.length === 1 && !/\d/.test(e.key)) {
            e.preventDefault();
            return false;
        }
    });

    // Валидация при потере фокуса
    phoneInput.addEventListener('blur', function(e) {
        validatePhone();
    });

    // Клик по полю ввода - убираем ошибку и даем фокус
    phoneInput.addEventListener('click', function(e) {
        phoneError.style.display = 'none';
        phoneInput.classList.remove('error');
        phoneInput.focus();
    });

    // Фокус на поле ввода - убираем ошибку
    phoneInput.addEventListener('focus', function(e) {
        phoneError.style.display = 'none';
        phoneInput.classList.remove('error');
    });

    // Функция валидации телефона
    function validatePhone() {
        const phonePattern = /^\+7 \(\d{3}\) \d{3}-\d{2}-\d{2}$/;
        const value = phoneInput.value.trim();

        if (value && !phonePattern.test(value)) {
            phoneError.textContent = 'Введите номер телефона в формате +7 (999) 999-99-99';
            phoneError.style.display = 'block';
            phoneInput.classList.add('error');
            return false;
        } else {
            if (phoneError) {
                phoneError.style.display = 'none';
            }
            phoneInput.classList.remove('error');
            return true;
        }
    }

    // Валидация при отправке формы
    const profileForm = document.getElementById('profile-form');
    if (profileForm) {
        profileForm.addEventListener('submit', function(e) {
            if (!validatePhone()) {
                e.preventDefault();
                phoneError.textContent = 'Пожалуйста, введите корректный номер телефона в формате +7 (999) 999-99-99';
                phoneError.style.display = 'block';
                phoneInput.classList.add('error');

                // Устанавливаем фокус на поле ввода и ставим курсор в конец
                phoneInput.focus();
                setTimeout(() => {
                    phoneInput.setSelectionRange(phoneInput.value.length, phoneInput.value.length);
                }, 10);

                return false;
            }
        });
    }

    // Инициализация при загрузке - форматируем существующий номер
    if (phoneInput.value) {
        const digits = phoneInput.value.replace(/[^\d]/g, '');
        if (digits) {
            phoneInput.value = formatPhone(digits);
        }
    }

    // Убираем ошибку при клике в любое место формы
    document.addEventListener('click', function(e) {
        if (e.target !== phoneInput && phoneInput.classList.contains('error')) {
            phoneError.style.display = 'none';
            phoneInput.classList.remove('error');
        }
    });
});