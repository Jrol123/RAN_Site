django.jQuery(document).ready(function ($) {
    $(document).ready(function () {
        var journalSelect = $('#id_article-0-journal');
        var typeField = $('.field-journal_types > div > div > div');
        var levelField = $('div.form-row.field-journal_types_levels > div > div.flex-container > div');
        function updateTypeAndLevel(journalId) {
            if (!journalId) {
                typeField.text('');
                levelField.text('');
                return;
            }
            // Запрос к серверу за данными журнала
            $.ajax({
                url: '/admin/core/journal-details/' + journalId + '/',
                success: function (data) {
                    var types = Object.values(data).map(item => item[0]);

                    // Устанавливаем выбранные значения для typeField (работает с multiple select)
                    typeField.text(types.join(', '));

                    // Собираем все уровни (вторые элементы кортежей) в массив строк
                    var levels = Object.values(data).map(item => item[2]);
                    // typeField.val(data.type_id);
                    levelField.text(levels.join(', '));
                }
            });
        }

        journalSelect.on('change', function () {
            var journalId = $(this).val();
            updateTypeAndLevel(journalId);
        });

        // // При загрузке страницы, если журнал уже выбран, заполняем поля
        // if (journalSelect.val()) {
        //     updateTypeAndLevel(journalSelect.val());
        // }
    });
});
