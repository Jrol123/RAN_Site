(function ($) {
    'use strict';

    $(document).ready(function () {
        // Скрываем/показываем инлайны в зависимости от выбранного типа публикации
        function toggleInlines() {
            var publicationType = $('#id_publication_type').val();

            // Скрываем все инлайны сначала
            $('.conference-inline').closest('.inline-group').hide();
            $('.presentation-inline').closest('.inline-group').hide();

            // Показываем нужные в зависимости от типа
            if (publicationType === 'conference') {
                $('.conference-inline').closest('.inline-group').show();
            } else if (publicationType === 'oral') {
                $('.presentation-inline').closest('.inline-group').show();
            }
        }

        // Инициализация при загрузке
        toggleInlines();

        // Обновление при изменении поля
        $('#id_publication_type').change(toggleInlines);

        // Для полиморфных инлайнов - показываем только выбранный тип
        function handlePolymorphicTypeChange() {
            var selectedType = $(this).val();
            var inlineDiv = $(this).closest('.inline-related');

            // Скрываем все дочерние секции
            inlineDiv.find('.polymorphic_child').hide();

            // Показываем только выбранную
            inlineDiv.find('.polymorphic_child_' + selectedType).show();
        }

        // Привязываем обработчик для селектора типа в полиморфном инлайне
        $(document).on('change', '.polymorphic_type_selector', handlePolymorphicTypeChange);

        // Инициализация при загрузке существующих полиморфных инлайнов
        $('.polymorphic_type_selector').each(function () {
            handlePolymorphicTypeChange.call(this);
        });
    });

})(django.jQuery);
