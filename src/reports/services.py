"""
Статистика
"""

from datetime import date, timedelta
from typing import Any, Callable

from django.contrib.auth import get_user_model
from django.db.models import Model, Q, QuerySet
from django.forms import ValidationError
from django.utils import timezone

from core.abstraction.abstractModels import current_year, dates_for_quartile
from core.models import Department
from expertise.models import Expertise
from field_study.models import FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import (
    Publication,
)

from conferences_presentations.models import (
    ConferencePresentation,
)
from reviews.models import QualifyingWork, ScientificWork
from scientific_guidance.models import ScientificGuidance

User = get_user_model()


class StatisticsService:
    """
    Расчет статистики.

    Объекты с периодами должны получаться **ПО НАЧАЛЬНОЙ ДАТЕ**
    """

    @staticmethod
    def _current_year(_: Any) -> tuple[str, tuple[date, date]]:
        """
        Текущий год

        Returns:
            tuple[str, tuple[date, date]]: Текущий год
        """
        return "Текущий Год", (
            date(timezone.now().year, 1, 1),
            date(timezone.now().year, 12, 31),
        )

    @staticmethod
    def _quartile(quartile: int = 1) -> tuple[str, tuple[date, date]]:
        """
        Квартиль этого года

        Args:
            quartile (int, optional): Квартиль. Defaults to 1.

        Raises:
            ValueError: Неправильно введённый квартиль (Должен быть от 1 до 4)

        Returns:
            tuple[str, tuple[date, date]]: Квартиль этого года
        """
        if quartile not in range(1, 5):
            raise ValueError("Квартиль должен быть от 1 до 4")
        return (
            f"Квартиль {quartile}",
            dates_for_quartile(current_year(), quartile),
        )

    TYPE_STR: dict[str, Callable[[int], tuple[str, tuple[date, date]]]] = {
        "current_year": _current_year,
        "quartile": _quartile,
    }

    MODELS: list[Model | dict[Model, list[str | list[str]]]] = [
        {Publication: list(Publication.TYPES.keys())},
        {ConferencePresentation: list(ConferencePresentation.TYPES.keys())},
        Expertise,
        FieldStudy,
        OrganizationalWork,
        ScientificWork,
        {QualifyingWork: list(QualifyingWork.TYPES.keys())},
        ScientificGuidance,
    ]  # type: ignore

    @classmethod
    def filter_objects(cls, filters: list[Q]) -> list[QuerySet]:

        def _recursive_work_with_lists(
            list_submodels: list[str | list[str]],
        ) -> list[Q]:
            filters: list[Q] = []
            for subtype in list_submodels:
                if isinstance(subtype, str):
                    filters.append(Q(**{f"{subtype}__isnull": False}))
                elif isinstance(subtype, list) and all(
                    type(x) in (list, str) for x in subtype
                ):
                    filters.extend(_recursive_work_with_lists(subtype))
                else:
                    raise ValueError("Неправильно составлен список MODELS")
            return filters

        result: list[QuerySet[Model]] = []
        for model in cls.MODELS:
            if isinstance(model, dict):
                main_model = list(model.keys())[0]
                qs = main_model.objects.filter(*filters).distinct()
                if isinstance(model[main_model], list) and all(
                    type(x) in [list, str] for x in model[main_model]
                ):
                    subfilters = _recursive_work_with_lists(model[main_model])
                    for subfilter in subfilters:
                        result.extend(qs.filter(subfilter))
            else:
                qs = model.objects.filter(*filters).distinct()
                result.extend(qs)  # type: ignore
        return result

    @classmethod
    def date_filter(cls, dates: tuple[date, date]) -> Q:
        return Q(date__gte=dates[0]) & Q(date__lte=dates[1])

    @classmethod
    def user_filter(cls, user: "User") -> Q:  # type: ignore
        return Q(author__employee=user)

    @classmethod
    def department_filter(cls, department: Department) -> Q:
        return Q(author__department_at_moment=department)

    @classmethod
    def get_filtered_objects(
        cls,
        input_dates: str | tuple[str, int] | tuple[date, date],
        user: "User | None" = None,  # type: ignore
        department: Department | None = None,
    ) -> list[QuerySet]:
        filters: list[Q] = []

        # region: Dates
        dates: tuple[date, date]

        # region: DateCheck
        if isinstance(input_dates, str) and input_dates in cls.TYPE_STR.keys():
            # `str`
            dates = cls.TYPE_STR[input_dates](-1)[
                1
            ]  # pyright: ignore[reportArgumentType]
        elif isinstance(input_dates, tuple):
            if len(input_dates) != 2:
                raise ValidationError("Неправильный формат `tuple`")
            if isinstance(input_dates[0], str) and isinstance(input_dates[1], int):
                # `tuple[str, int]`
                if input_dates[0] not in cls.TYPE_STR.keys():
                    raise ValidationError(
                        f"Неправильный тип даты. Доступные типы: {list(cls.TYPE_STR.keys())}"
                    )
                dates = cls.TYPE_STR[input_dates[0]](input_dates[1])[
                    1
                ]  # pyright: ignore[reportArgumentType]
            elif all([isinstance(input_dates[idx], date) for idx in range(2)]):
                # `tuple[date, date]`
                dates = input_dates  # pyright: ignore[reportAssignmentType]
        # endregion

        filters.append(cls.date_filter(dates))
        # endregion

        # region: User/Department
        if user is None and department is None:
            raise ValidationError("Укажите пользователя или департамент")
        if department is None:
            filters.append(cls.user_filter(user))  # pyright: ignore[reportArgumentType]
        else:
            filters.append(cls.department_filter(department))
        # endregion

        result = cls.filter_objects(filters)

        return result
