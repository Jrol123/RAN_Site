(function($) {
    $(document).ready(function() {
        function toggleInlines() {
            var workType = $('#id_work_type').val();
            
            // Показываем/скрываем инлайн для диссертационной работы
            $('.degree-work-inline').toggle(workType === 'degree');
            
            // Показываем/скрываем инлайн для магистерской работы
            $('.masters-work-inline').toggle(workType === 'masters');
        }
        
        // Обработчик изменения типа работы
        $('#id_work_type').change(toggleInlines);
        
        // Инициализация при загрузке
        toggleInlines();
    });
})(django.jQuery);