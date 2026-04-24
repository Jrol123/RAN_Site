(function ($) {
    'use strict';

    $(document).ready(function () {
        // Функция для определения смещения {id}
        function getMoveId(){
            const elems = document.getElementsByClassName("inline-hasvaluecriteria");
            const elem = elems[0];

            return parseInt(elem.id[elem.id.length - 1]);
        }

        // Функция для извлечения {id} из строки вида "name_selected_attribute_123"
        function extractIdFromAttributeField(field) {
            const match = field.id.match(/^name_selected_attribute_(.+)$/);
            return match ? match[1] : null;
        }

        // Обработка одной пары: поле-источник и контейнер Select2
        function processPair(sourceField) {
            const moveId = getMoveId();
            var id = extractIdFromAttributeField(sourceField);
            if (!id) return;
            id = parseInt(id) + moveId;


            // Установка значения через API Select2 (рекомендуется)
            const id_str = "id_criteria-" + String(id) + "-verbose_attribute_name";
            const selectElement = document.getElementById(id_str);
            if (selectElement) {
                const newValue = sourceField.value || sourceField.textContent || '';
                // Пытаемся установить значение; Select2 сам обновит контейнер
                $(selectElement).val(newValue).trigger('change');
                // Если значение не найдено, можно добавить опцию на лету (при необходимости):
                if ($(selectElement).val() !== newValue) {
                    const newOption = new Option(newValue, newValue, true, true);
                    $(selectElement).append(newOption).trigger('change');
                }
            }
        }

        // Функция для поиска и обработки всех существующих пар
        function processAllExisting() {
            const sourceFields = document.querySelectorAll('[id^="name_selected_attribute_"]');
            sourceFields.forEach(processPair);
        }

        // MutationObserver для отслеживания появления новых контейнеров
        let observer;
        let timeoutId;

        function startObserving() {
            observer = new MutationObserver(function (mutations) {
                let shouldProcess = false;
                for (const mut of mutations) {
                    if (mut.type === 'childList' && mut.addedNodes.length) {
                        // Проверяем, появился ли хотя бы один нужный элемент
                        for (const node of mut.addedNodes) {
                            if (node.nodeType === Node.ELEMENT_NODE) {
                                if (node.matches?.('[id^="select2-id_criteria-"]') ||
                                    node.querySelector?.('[id^="select2-id_criteria-"]')) {
                                    shouldProcess = true;
                                    break;
                                }
                            }
                        }
                    }
                    if (shouldProcess) break;
                }
                if (shouldProcess) {
                    processAllExisting();
                    // После обработки новых элементов запускаем таймер на отключение
                    resetDisconnectTimer();
                }
            });

            observer.observe(document.body, {
                childList: true,
                subtree: true
            });

            // Первичная обработка (на случай, если элементы уже есть)
            processAllExisting();

            // Таймер для отключения наблюдения через 500 мс после последней обработки
            resetDisconnectTimer();
        }

        function resetDisconnectTimer() {
            clearTimeout(timeoutId);
            timeoutId = setTimeout(function () {
                if (observer) {
                    observer.disconnect();
                    observer = null;
                    // console.log('Наблюдение за Select2 остановлено (больше нет новых строк).');
                }
            }, 500);
        }

        // Запускаем наблюдение
        startObserving();
    });
})(django.jQuery);
