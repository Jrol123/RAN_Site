(function ($) {
    'use strict';

    $(document).ready(function () {
        var $isInner = $('#id_is_inner');
        var $organization = $('#id_organization').closest('.form-row');
        var $organization_div = $('div.field-organization').closest('.form-row');

        function toggleOrganizationField() {
            if ($isInner[0].value == "True" || $isInner.is(':checked')) {
                $organization.hide();
                $organization_div.hide();
            } else {
                $organization.show();
                $organization_div.show();
            }
        }

        // Привязываем обработчик
        $isInner.on('change', toggleOrganizationField);

        // Инициализация
        toggleOrganizationField();
    });

})(django.jQuery);
