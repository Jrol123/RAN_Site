(function ($) {
    'use strict';

    $(document).ready(function () {
        var $isInner = $('#id_is_inner');
        var $organization = $('#id_organization').closest('.form-row');

        function toggleOrganizationField() {
            if ($isInner.is(':checked')) {
                $organization.hide();
            } else {
                $organization.show();
            }
        }

        // Привязываем обработчик
        $isInner.on('change', toggleOrganizationField);

        // Инициализация
        toggleOrganizationField();
    });

})(django.jQuery);
