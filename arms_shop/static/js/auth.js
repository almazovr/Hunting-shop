document.addEventListener('DOMContentLoaded', function() {
    const modal = document.getElementById('authModal');
    const loginLink = document.getElementById('loginLink');
    const registerLink = document.getElementById('registerLink');
    const modalClose = document.getElementById('modalClose');
    const tabs = document.querySelectorAll('.modal-tab');
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    const cancelLogin = document.getElementById('cancelLogin');
    const cancelRegister = document.getElementById('cancelRegister');

    // Открытие модального окна для входа
    if (loginLink) {
        loginLink.addEventListener('click', function(e) {
            e.preventDefault();
            showModal('login');
        });
    }

    // Открытие модального окна для регистрации
    if (registerLink) {
        registerLink.addEventListener('click', function(e) {
            e.preventDefault();
            showModal('register');
        });
    }

    // Закрытие модального окна
    if (modalClose) {
        modalClose.addEventListener('click', hideModal);
    }
    if (cancelLogin) {
        cancelLogin.addEventListener('click', hideModal);
    }
    if (cancelRegister) {
        cancelRegister.addEventListener('click', hideModal);
    }

    // Закрытие модального окна при клике вне его
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                hideModal();
            }
        });
    }

    // Переключение между вкладками
    tabs.forEach(tab => {
        tab.addEventListener('click', function() {
            const tabName = this.dataset.tab;
            tabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');

            if (tabName === 'login') {
                loginForm.classList.remove('hidden');
                registerForm.classList.add('hidden');
            } else {
                loginForm.classList.add('hidden');
                registerForm.classList.remove('hidden');
            }
        });
    });

    // Обработка формы входа
    const loginFormSubmit = document.getElementById('loginFormSubmit');
    if (loginFormSubmit) {
        loginFormSubmit.addEventListener('submit', function(e) {
            e.preventDefault();
            handleLogin();
        });
    }

    // Обработка формы регистрации
    const registerFormSubmit = document.getElementById('registerFormSubmit');
    if (registerFormSubmit) {
        registerFormSubmit.addEventListener('submit', function(e) {
            e.preventDefault();
            handleRegister();
        });
    }

    // Функция входа
    function handleLogin() {
        const identifier = document.getElementById('loginEmail').value;
        const password = document.getElementById('loginPassword').value;

        // Валидация
        let isValid = true;
        if (!identifier) {
            showError('loginEmailError', 'Пожалуйста, введите email или имя пользователя');
            isValid = false;
        } else {
            hideError('loginEmailError');
        }

        if (!password) {
            showError('loginPasswordError', 'Пожалуйста, введите пароль');
            isValid = false;
        } else {
            hideError('loginPasswordError');
        }

        if (!isValid) return;

        // Отправка данных на сервер
        const formData = new FormData();
        formData.append('identifier', identifier);
        formData.append('password', password);
        formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

        fetch('/login/', {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showSuccessMessage('Вход выполнен успешно!');
                setTimeout(() => {
                    hideModal();
                    location.reload(); // Обновить страницу
                }, 1000);
            } else {
                if (data.errors) {
                    showError('loginEmailError', data.errors.identifier || data.errors.general || '');
                    showError('loginPasswordError', data.errors.password || '');
                }
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showError('loginEmailError', 'Ошибка при входе. Попробуйте позже.');
        });
    }

    // Функция регистрации
    function handleRegister() {
        const username = document.getElementById('registerName').value;
        const email = document.getElementById('registerEmail').value;
        const phone = document.getElementById('registerPhone').value;
        const password = document.getElementById('registerPassword').value;
        const confirmPassword = document.getElementById('registerConfirmPassword').value;

        // Валидация
        let isValid = true;

        if (!username || username.length < 3) {
            showError('registerNameError', 'Имя должно содержать не менее 3 символов');
            isValid = false;
        } else {
            hideError('registerNameError');
        }

        if (!email) {
            showError('registerEmailError', 'Пожалуйста, введите email');
            isValid = false;
        } else if (!validateEmail(email)) {
            showError('registerEmailError', 'Неверный формат email');
            isValid = false;
        } else {
            hideError('registerEmailError');
        }

        if (!password) {
            showError('registerPasswordError', 'Пожалуйста, введите пароль');
            isValid = false;
        } else if (password.length < 6) {
            showError('registerPasswordError', 'Пароль должен быть не менее 6 символов');
            isValid = false;
        } else {
            hideError('registerPasswordError');
        }

        if (!confirmPassword) {
            showError('registerConfirmPasswordError', 'Пожалуйста, подтвердите пароль');
            isValid = false;
        } else if (password !== confirmPassword) {
            showError('registerConfirmPasswordError', 'Пароли не совпадают');
            isValid = false;
        } else {
            hideError('registerConfirmPasswordError');
        }

        if (!isValid) return;

        // Отправка данных на сервер
        const formData = new FormData();
        formData.append('username', username);
        formData.append('email', email);
        formData.append('password', password);
        formData.append('phone', phone);
        formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

        fetch('/register/', {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showSuccessMessage('Регистрация успешна!');
                setTimeout(() => {
                    hideModal();
                    location.reload(); // Обновить страницу
                }, 1000);
            } else {
                if (data.errors) {
                    showError('registerNameError', data.errors.username || '');
                    showError('registerEmailError', data.errors.email || '');
                    showError('registerPasswordError', data.errors.password || '');
                    showError('registerConfirmPasswordError', data.errors.password || '');
                    if (data.errors.general) {
                        alert(data.errors.general);
                    }
                }
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showError('registerNameError', 'Ошибка при регистрации. Попробуйте позже.');
        });
    }

    // Функции
    function showModal(tab) {
        if (!modal) return;
        modal.classList.add('active');
        tabs.forEach(t => t.classList.remove('active'));

        if (tab === 'login') {
            document.querySelector('[data-tab="login"]').classList.add('active');
            loginForm.classList.remove('hidden');
            registerForm.classList.add('hidden');
        } else {
            document.querySelector('[data-tab="register"]').classList.add('active');
            loginForm.classList.add('hidden');
            registerForm.classList.remove('hidden');
        }
    }

    function hideModal() {
        if (!modal) return;
        modal.classList.remove('active');
        // Очистка форм
        const loginFormSubmit = document.getElementById('loginFormSubmit');
        const registerFormSubmit = document.getElementById('registerFormSubmit');
        if (loginFormSubmit) loginFormSubmit.reset();
        if (registerFormSubmit) registerFormSubmit.reset();
        clearErrors();
    }

    function showError(elementId, message) {
        const element = document.getElementById(elementId);
        if (element && message) {
            element.textContent = message;
            element.style.display = 'block';
        }
    }

    function hideError(elementId) {
        const element = document.getElementById(elementId);
        if (element) {
            element.style.display = 'none';
        }
    }

    function clearErrors() {
        document.querySelectorAll('.error').forEach(el => {
            el.style.display = 'none';
        });
    }

    function validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }

    function showSuccessMessage(message) {
        alert(message);
    }

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Закрытие модального окна при нажатии на клавишу Escape
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && modal && modal.classList.contains('active')) {
            hideModal();
        }
    });
});