from django.shortcuts import render

# views.py
import csv
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.contrib.admin.views.decorators import staff_member_required
from .models import IndividualReport, DepartmentReport


@staff_member_required
def generate_individual_report(request, object_id):
    obj = get_object_or_404(IndividualReport, pk=object_id)

    print("I AM ALIVE!")
    
    # obj += 1

    if request.method == "POST":
        # Получаем переданные данные
        selected_ids = request.POST.getlist("selected_items")  # список ID
        report_format = request.POST.get("format", "csv")

        # Здесь ваша логика генерации отчёта
        # Можно вернуть файл сразу
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="report_{obj.pk}.csv"'
        writer = csv.writer(response)
        writer.writerow(["Selected IDs", "Object Name"])
        # for item_id in selected_ids:
        #     writer.writerow([item_id, obj.name])  # пример

        # Если возвращаете файл, браузер останется на текущей странице
        messages.success(request, "Отчёт сгенерирован")
        return response

        # Если же вы хотите сохранить файл на сервере и показать сообщение:

        # return redirect(reverse('admin:myapp_mymodel_change', args=[object_id]))
    print("I didn't return anything")

    # Если GET-запрос – возможно, просто редирект на страницу редактирования
    return redirect(reverse("admin:reports_individualreport_change", args=[object_id]))
