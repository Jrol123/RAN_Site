from typing import Type

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.contenttypes.models import ContentType
from django.db.models import Model
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from docxtpl import DocxTemplate

from conferences_presentations.models import (
    Conference,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from expertise.models import Expertise
from field_study.models import FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import Article, Collection, FieldResearchReport, Monograph
from reviews.models import DegreeWork, MastersWork, ScientificWork
from scientific_guidance.models import ScientificGuidance

from .models import DepartmentReport, IndividualReport, ReportItem


def _get_content_type_map() -> dict[Type[Model], int]:
    """Возвращает словарь `{Model: content_type_id}`"""
    list_models: list[Type[Model]] = [
        Expertise,
        FieldStudy,
        OrganizationalWork,
        ScientificWork,
        ScientificGuidance,
        DegreeWork,
        MastersWork,
        Conference,
        MediaPresentation,
        EducationalScientificPresentation,
        ScientificPresentation,
        PopScientificPresentation,
        Article,
        Monograph,
        FieldResearchReport,
        Collection,
    ]
    mapping = {}
    for obj in list_models:
        mapping[obj] = ContentType.objects.get_for_model(obj)
    return mapping


@staff_member_required
def statistics_view(request) -> HttpResponse:
    context = {}
    return render(request, "admin/reports/Statistics/statistics.html", context)


@staff_member_required
def generate_individual_report(
    request, object_id
) -> HttpResponse | HttpResponseRedirect:
    obj = get_object_or_404(IndividualReport, pk=object_id)

    content_types = _get_content_type_map()

    if request.method == "POST":
        # region: Get  data
        user = obj.created_by
        report_items = obj.r_items.select_related().all()
        # endregion

        dict_objects = {}
        for model in [
            Expertise,
            FieldStudy,
            OrganizationalWork,
            ScientificWork,
            ScientificGuidance,
            DegreeWork,
            MastersWork,
            Conference,
            MediaPresentation,
            EducationalScientificPresentation,
            ScientificPresentation,
            PopScientificPresentation,
            Article,
            Monograph,
            FieldResearchReport,
            Collection,
        ]:
            filtered_objs = report_items.filter(content_type=content_types[model])
            lt = []
            for filtered_obj in filtered_objs:
                lt.append((filtered_obj, filtered_obj.content_object))
            dict_objects[model._meta.model_name] = {
                "title": model._meta.verbose_name,
                "params": lt,
            }

        response = HttpResponse(content_type="text/docx")
        response["Content-Disposition"] = (
            f'attachment; filename="IndividualReport_{obj.start_date.year}.docx"'
        )

        doc = DocxTemplate(
            "./src/reports/report_templates/IndividualReportTemplate.docx"
        )
        doc_context = {
            "user": user,
            "dict_objects": dict_objects,
        }
        doc.render(doc_context)
        doc.save(response)

        # Если возвращаете файл, браузер останется на текущей странице
        return response
    print("I didn't return anything")

    # Если GET-запрос – возможно, просто редирект на страницу редактирования
    return redirect(reverse("admin:reports_individualreport_change", args=[object_id]))


@staff_member_required
def generate_department_report(
    request, object_id
) -> HttpResponse | HttpResponseRedirect:
    obj = get_object_or_404(DepartmentReport, pk=object_id)

    content_types = _get_content_type_map()

    if request.method == "POST":
        # region: Get  data
        user = obj.created_by
        report_ids = request.POST.getlist("IndividualReport")  # список ID
        filtered_reports = [
            IndividualReport.objects.filter(pk=idx).select_related().first()
            for idx in report_ids
        ]
        filtered_objects = []

        for report in filtered_reports:
            filtered_objects.extend(report.r_items.select_related().all())
        selected_objects = list(filter(lambda rp: rp.is_selected_department, filtered_objects))
        """Объекты с пометкой 'главный результат департамента'"""
        # endregion

        dict_objects = {}
        for model in [
            Expertise,
            FieldStudy,
            OrganizationalWork,
            ScientificWork,
            ScientificGuidance,
            DegreeWork,
            MastersWork,
            Conference,
            MediaPresentation,
            EducationalScientificPresentation,
            ScientificPresentation,
            PopScientificPresentation,
            Article,
            Monograph,
            FieldResearchReport,
            Collection,
        ]:
            filtered_objs = filter(lambda rp: rp.content_type==content_types[model], filtered_objects)
            lt = []
            for filtered_obj in filtered_objs:
                lt.append((filtered_obj, filtered_obj.content_object))
            dict_objects[model._meta.model_name] = {
                "title": model._meta.verbose_name,
                "params": lt,
            }

        response = HttpResponse(content_type="text/docx")
        response["Content-Disposition"] = (
            f'attachment; filename="DepartmentReport_{obj.start_date.year}.docx"'
        )

        doc = DocxTemplate(
            "./src/reports/report_templates/DepartmentReportTemplate.docx"
        )
        doc_context = {
            "user": user,
            "dict_objects": dict_objects,
        }
        doc.render(doc_context)
        doc.save(response)

        # Если возвращаете файл, браузер останется на текущей странице
        return response
    print("I didn't return anything")

    # Если GET-запрос – возможно, просто редирект на страницу редактирования
    return redirect(reverse("admin:reports_departmentreport_change", args=[object_id]))
