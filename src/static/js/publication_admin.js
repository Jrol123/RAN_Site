django.jQuery(document).ready(function ($) {
    //#region: Inlines
    function toggleInlines() {
        var type = $('#id_publication_type').val();
        $('.article-inline').toggle(type === 'article');

        $('.monograph-inline').toggle(type === 'monograph');
        $('.basic_author-inline').toggle(type === 'monograph');

        $('.field_research_report-inline').toggle(type === 'field_research_report');
        $('.author_only-inline').toggle(type === 'field_research_report');

        $('.collection-inline').toggle(type === 'collection');


        $('.author_no_role-inline').toggle(['collection', 'article'].includes(type));
    }

    // Вызываем при загрузке страницы
    toggleInlines();

    // И при изменении поля type
    $('#id_publication_type').change(toggleInlines);
    //#endregion: Inlines
});
