(function ($) {
    'use strict';

    $(document).ready(function () {
        var $category = $('#id_category');
        var $workType = $('#id_work_type');
        // var $datesStart = $('#id_dates_0');
        // var $datesEnd = $('#id_dates_1');

        // Маппинг категорий к допустимым типам работ
        var categoryToWorkType = {
            'Научная': ['Конференция', 'Семинар'],
            'Учебная': ['Курс лекций', 'Цикл семинаров'],
            'Научно-просветительская': ['Лекция', 'Лекторий', 'Выставка'],
            '': ['']
        };

        // Функция для обновления доступных типов работ
        function updateWorkTypeOptions() {
            var selectedCategory = $category.val();
            var currentWorkType = $workType.val();

            var $workTypeContainer = $workType.closest('.form-row');

            // Сохраняем все варианты
            var allOptions = $workType.find('option').clone();

            if (selectedCategory && categoryToWorkType[selectedCategory]) {
                var allowedTypes = categoryToWorkType[selectedCategory];

                $workTypeContainer.show();

                // Очищаем и добавляем только разрешенные варианты
                $workType.empty();

                // Добавляем пустой вариант
                $('<option>').val('').text('---------').appendTo($workType);

                // Добавляем разрешенные варианты
                $.each(allowedTypes, function (index, value) {
                    var $option = $('<option>')
                        .val(value)
                        .text(value);

                    if (value === currentWorkType) {
                        $option.prop('selected', true);
                    }

                    $option.appendTo($workType);
                });

                // Если текущее значение не входит в разрешенные, сбрасываем
                if (currentWorkType && allowedTypes.indexOf(currentWorkType) === -1) {
                    $workType.val('');
                }
            } else {
                // Если категория не выбрана, показываем все варианты
                // $workType.empty().append(allOptions);
                $workType.val('');
                $workType.empty();

                $workTypeContainer.hide();
            }
        }

        // Обработчики событий
        $category.on('change', updateWorkTypeOptions);
        // $datesStart.on('change', autoFillDates);
        // $datesEnd.on('change', autoFillDates);

        // Инициализация при загрузке
        updateWorkTypeOptions();
    });

})(django.jQuery);
