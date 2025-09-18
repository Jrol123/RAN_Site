// static/admin/js/publication_inlines.js
django.jQuery(document).ready(function($) {
    function toggleInlines() {
        var type = $('#id_publication_type').val();
        console.log(type);
        $('.article-inline').toggle(type === 'article');
        $('.monograph-inline').toggle(type === 'monograph');
        $('.field_research_report-inline').toggle(type === 'field_research_report')
        $('.collection-inline').toggle(type === 'collection')
    }

    // Вызываем при загрузке страницы
    toggleInlines();

    // И при изменении поля type
    $('#id_publication_type').change(toggleInlines);
});