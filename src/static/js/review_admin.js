(function ($) {
    $(document).ready(function () {
        function toggleInlines() {
            var reviewType = $('#id_review_type').val();

            // Показываем/скрываем инлайны в зависимости от типа рецензии
            $('.scientific-work-inline').toggle(reviewType === 'scientific');
            $('.qualifying-work-inline').toggle(reviewType === 'qualifying');

            // Если есть QualifyingWork, управляем его подтипами
            if (reviewType === 'qualifying') {
                // Проверяем work_type в форме QualifyingWork
                var workType = $('#id_qualifying_work-0-work_type').val();
                $('.degree-work-inline').toggle(workType === 'degree');
                $('.masters-work-inline').toggle(workType === 'masters');
            } else {
                $('.degree-work-inline, .masters-work-inline').hide();
            }
        }

        // Обработчик изменения типа рецензии
        $('#id_review_type').change(toggleInlines);

        // Обработчик изменения типа квалификационной работы
        $('#id_qualifying_work-0-work_type').change(toggleInlines);
        // $(document).on('change', '#id_qualifying_work-0-work_type', toggleInlines);

        // Инициализация при загрузке
        toggleInlines();
    });
})(django.jQuery);
