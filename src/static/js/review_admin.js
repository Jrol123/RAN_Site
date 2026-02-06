(function ($) {
    $(document).ready(function () {
        function toggleInlines() {
            var reviewType = $('#id_review_type').val();

            console.log(reviewType)
            
            // Показываем/скрываем инлайны научных работ
            $('.scientific-work-inline').toggle(reviewType === 'scientific');

            // Показываем/скрываем инлайны квалификационных работ
            var qualifyingVisible = reviewType === 'qualifying';
            $('.qualifying-work-inline').toggle(qualifyingVisible);

            // Если есть QualifyingWork, проверяем его тип
            if (qualifyingVisible) {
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
        $(document).on('change', '#id_qualifying_work-0-work_type', toggleInlines);

        // Инициализация при загрузке
        toggleInlines();
    });
})(django.jQuery);
