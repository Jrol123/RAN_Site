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
                    typeField.val(data.type);
                    levelField.val(data.level);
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
