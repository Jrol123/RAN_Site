django.jQuery(document).ready(function ($) {
    //#region extra fields 
    function updateExtraFields(checkbox) {
        var key = checkbox.id.replace('chk_', '');
        var d_key = 'd_' + key;
        var d_checkbox = $('.work-checkbox-d#' + "chk_" + d_key);

        var extraDiv = $('#extra_' + key);
        if (checkbox.checked | d_checkbox.is(":checked")) {
            extraDiv.show();
        } else {
            extraDiv.hide();
        }
    }

    // Инициализация при загрузке
    $('.work-checkbox').each(function () {
        updateExtraFields(this);
    });

    // Обработчик изменения
    $('.work-checkbox').change(function () {
        updateExtraFields(this);
    });
    //#endregion extra fields
    //#region status
    /**
     * При выборе определённых значений в select'е удаляет элементы с указанными значениями.
     * @param {string|jQuery} selectElement - селектор или jQuery-объект целевого select'а.
     * @param {Array} triggerValues - массив значений select'а, при которых происходит удаление.
     * @param {string} targetSelector - селектор элементов, которые нужно удалить (например, '#other-select option').
     * @param {Array} valuesToRemove - массив значений, которые должны быть удалены у целевых элементов.
     * @param {string} [valueAttribute='value'] - атрибут, по которому сравнивается значение (по умолчанию 'value').
     */
    function removeElementsOnSelect(selectElement, triggerValues, targetSelector, valuesToRemove, valuesToDisable, valueAttribute = 'value') {
        var $select = django.jQuery(selectElement);

        function performRemoval() {
            django.jQuery(targetSelector).each(function () {
                if (valuesToRemove.includes(django.jQuery(this).attr(valueAttribute))) {
                    if (valuesToDisable.includes(django.jQuery(this).attr(valueAttribute))) {
                        django.jQuery(this).remove();
                    }
                    else {
                        django.jQuery(this).prop('disabled', true);
                    }
                }
            });
        }

        function performDisable() {
            django.jQuery(targetSelector).each(function () {
                if (valuesToDisable.includes(django.jQuery(this).attr(valueAttribute))) {
                    django.jQuery(this).prop('disabled', true);
                    $select.prop('readonly', true);
                    $select.prop('disabled', true);
                }
            });
        }

        // Выполнить при загрузке, если уже выбрано подходящее значение
        if (triggerValues.includes($select.val())) {
            performRemoval();
        }
        else {
            performDisable();
        }
    }
    removeElementsOnSelect(
        '#id_status',
        ['draft', "in_progress", "declined"],
        '#id_status option',
        ['declined', 'accepted'],
        ['accepted']
    );
    //#endregion
});

django.jQuery(function ($) {
    $('form').on('submit', function () {
        $(this).find('option').each(function () {
            $(this).prop('disabled', false);
            $(this).prop('readonly', false)
        });
        $(this).find('select').prop('disabled', false);
        $(this).find('select').prop('readonly', false);
    });
});

