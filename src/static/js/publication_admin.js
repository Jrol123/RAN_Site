django.jQuery(document).ready(function ($) {
    //#region Inlines
    function toggleInlines(type) {
        $('.article-inline').toggle(type === 'article');

        $('.monograph-inline').toggle(type === 'monograph');
        $('.basic_author-inline').toggle(type === 'monograph');

        $('.field_research_report-inline').toggle(type === 'field_research_report');
        $('.author_only-inline').toggle(type === 'field_research_report');

        $('.collection-inline').toggle(type === 'collection');


        $('.author_no_role-inline').toggle(['collection', 'article'].includes(type));
    }

    toggleInlines($('#id_publication_type').val());
    //#endregion Inlines
    //#region FieldResearchTripInline
    function hideFieldResearchTripFields(type) {
        var is_frt = type === "field_research_report";
        $('.field-quarter_publication').toggle(!is_frt);
        $('.field-year_publication').toggle(!is_frt);
    }

    hideFieldResearchTripFields($('#id_publication_type').val());
    //#endregion MonographInline
    $('#id_publication_type').on("change", function () {
        var type = $(this).val();
        toggleInlines(type);
        hideFieldResearchTripFields(type);
    });
});
