(function ($) {
    'use strict';

    $(document).ready(function () {
        // Функция для показа/скрытия инлайнов в зависимости от типа публикации
        function toggleInlines() {
            var publicationType = $('#id_publication_type').val();

            if (publicationType === 'conference') {
                console.log('conference has been chosen')
                $('.conference-inline').show();
                $('.presentation-inline').hide();
            } else if (publicationType === 'oral') {
                $('.conference-inline').hide();
                $('.presentation-inline').show();
            } else {
                // Если тип не выбран, скрываем все
                $('.conference-inline, .presentation-inline').hide();
            }
        }

        // Привязываем изменение поля publication_type
        $('#id_publication_type').on('change', toggleInlines);

        // Вызываем при загрузке страницы
        toggleInlines();

        // // Также обрабатываем динамически добавленные формы
        // $(document).on('formset:added', function (event, $row, formsetName) {
        //     toggleInlines();
        // });
    });

})(django.jQuery);
