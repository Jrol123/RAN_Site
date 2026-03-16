django.jQuery(document).ready(function ($) {
    $(document).ready(function () {
        // Находим все select'ы типа журнала в инлайн-формах
        // Используем django.jQuery
        // var django = window.django || { jQuery: $ };
        // var $ = django.jQuery;

        function setupTypeChangeHandler(row) {
            var $typeSelect = $(row).find('[id$="journal_type"]');
            var $levelSelect = $(row).find('[id$="level"]');

            console.log($typeSelect);
            console.log($levelSelect);

            $typeSelect.on('change', function () {
                // Очищаем выбранное значение в квартиле
                // Для Select2 очистка делается через val(null).trigger('change')
                if ($levelSelect.data('select2')) {
                    $levelSelect.val(null).trigger('change');
                } else {
                    $levelSelect.val('');
                }
            });
        }

        // Для уже существующих строк
        $('.inline-related').each(function () {
            setupTypeChangeHandler(this);
        });

        // Для новых динамически добавляемых строк (через "Add another")
        $('.add-row a').on('click', function () {
            // Даем время на создание DOM, затем ищем последнюю добавленную строку
            setTimeout(function () {
                var $lastRow = $('.inline-related').last();
                setupTypeChangeHandler($lastRow);
            }, 100);
        });
    });
});
