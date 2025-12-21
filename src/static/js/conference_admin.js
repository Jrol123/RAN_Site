// static/js/conference_admin.js
(function ($) {
    'use strict';

    $(document).ready(function () {
        // Функция для показа/скрытия инлайнов в зависимости от типа публикации
        function toggleInlines() {
            var publicationType = $('#id_publication_type').val();

            if (publicationType === 'conference') {
                console.log('conference has been chosen');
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

        // Функция для управления отображением полей в зависимости от вида выступления
        function togglePresentationFields() {
            $('.presentation-inline .inline-related:not(.empty-form)').each(function () {
                var $presentation = $(this);
                var presentationType = $presentation.find('select[name$="-presentation_type"]').val();

                // Скрываем все специфичные блоки полей
                $presentation.find('.specific-fields').hide();

                // Показываем только соответствующий тип
                if (presentationType) {
                    console.log("here's the thing: ", presentationType + '-fields')
                    $presentation.find(presentationType + '-fields').show();
                }
            });
        }

        // Привязываем изменение поля publication_type
        $('#id_publication_type').on('change', function () {
            toggleInlines();
            // При переключении на oral нужно обновить поля выступлений
            if ($(this).val() === 'oral') {
                togglePresentationFields();
            }
        });

        // Привязываем изменение вида выступления
        $(document).on('change', 'select[name$="-presentation_type"]', togglePresentationFields);

        // Вызываем при загрузке страницы
        toggleInlines();
        togglePresentationFields();

        // Обрабатываем динамически добавленные формы
        $(document).on('formset:added', function (event, $row, formsetName) {
            if (formsetName === 'ConferencePresentation') {
                // Новая форма презентации добавлена
                togglePresentationFields();
            }
        });
    });

})(django.jQuery);
