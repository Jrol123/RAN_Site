django.jQuery(document).ready(function ($) {
    //#region: extra fields 
    function updateExtraFields(checkbox) {
        var key = checkbox.id.replace('chk_d_', '');
        var e_key = 'e_' + key;
        var e_checkbox = $('.user-checkbox#' + "chk_" + e_key);

        var extraDiv = $('#extra_' + key);
        if (checkbox.checked | e_checkbox.is(":checked")) {
            extraDiv.show();
        } else {
            extraDiv.hide();
        }
    }

    // Инициализация при загрузке
    $('.department-checkbox').each(function () {
        updateExtraFields(this);
    });

    // Обработчик изменения
    $('.department-checkbox').change(function () {
        updateExtraFields(this);
    });
    //#endregion
});
