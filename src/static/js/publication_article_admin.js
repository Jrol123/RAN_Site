django.jQuery(document).ready(function ($) {
    $(document).ready(function () {
        var journalSelect = $('#id_article-0-journal');
        var typeField = $('#id_journal_type');
        var levelField = $('#id_journal_type_level');

        function updateTypeAndLevel(journalId) {
            if (!journalId) {
                typeField.val('');
                levelField.val('');
                return;
            }
            // Запрос к серверу за данными журнала
            $.ajax({
                url: '/admin/core/journal-details/' + journalId + '/',
                success: function (data) {
                    var typeIds = Object.keys(data).map(Number);

                    // Устанавливаем выбранные значения для typeField (работает с multiple select)
                    typeField.val(typeIds);

                    // Собираем все уровни (вторые элементы кортежей) в массив строк
                    var levels = Object.values(data).map(item => item[1]);
                    // typeField.val(data.type_id);
                    levelField.val(levels);
                }
            });
        }

        journalSelect.on('change', function () {
            var journalId = $(this).val();
            updateTypeAndLevel(journalId);
        });

        // При загрузке страницы, если журнал уже выбран, заполняем поля
        if (journalSelect.val()) {
            updateTypeAndLevel(journalSelect.val());
        }
    });
});
