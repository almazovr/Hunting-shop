document.addEventListener('DOMContentLoaded', function() {
    const carousel = document.getElementById('carousel');
    const dots = document.querySelectorAll('.carousel-dot');
    const slides = document.querySelectorAll('.carousel-slide');

    let currentIndex = 0;
    const totalSlides = slides.length;
    let autoSlideInterval;

    // Функция переключения слайда
    function goToSlide(index) {
        // Обновляем активную точку
        dots.forEach(dot => dot.classList.remove('active'));
        dots[index].classList.add('active');

        // Обновляем позиции слайдов
        slides.forEach((slide, i) => {
            const pos = getSlidePosition(i, index);
            slide.setAttribute('data-pos', pos);
            slide.className = `carousel-slide ${pos}`;
        });

        currentIndex = index;
    }

    // Определяем позицию слайда относительно текущего
    function getSlidePosition(slideIndex, activeIndex) {
        const diff = slideIndex - activeIndex;

        if (diff === 0) return 'center';
        if (diff === -1 || (activeIndex === 0 && slideIndex === totalSlides - 1)) return 'left';
        if (diff === 1 || (activeIndex === totalSlides - 1 && slideIndex === 0)) return 'right';

        return 'hidden';
    }

    // Следующий слайд
    function nextSlide() {
        const nextIndex = (currentIndex + 1) % totalSlides;
        goToSlide(nextIndex);
    }

    // Предыдущий слайд
    function prevSlide() {
        const prevIndex = (currentIndex - 1 + totalSlides) % totalSlides;
        goToSlide(prevIndex);
    }

    // Обработчик клика по точкам
    dots.forEach((dot, index) => {
        dot.addEventListener('click', () => {
            goToSlide(index);
            resetAutoSlide();
        });
    });

    // Автоматическое переключение каждые 5 секунд
    function startAutoSlide() {
        autoSlideInterval = setInterval(nextSlide, 5000);
    }

    function resetAutoSlide() {
        clearInterval(autoSlideInterval);
        startAutoSlide();
    }

    // Запуск карусели
    goToSlide(0);
    startAutoSlide();


});