"""
Статистика
"""

from datetime import datetime, timedelta
from typing import Any, Callable, Optional

from django.contrib.auth import get_user_model
from django.db.models import Model, Q, QuerySet
from django.forms import ValidationError
from django.utils import timezone

from core.models import Department
from expertise.models import Expertise
from field_study.models import FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import (
    Publication,
    Article,
    FieldResearchReport,
    Monograph,
    Collection,
)

from conferences_presentations.models import (
    Conference,
    ConferencePresentation,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from reviews.models import ScientificWork

User = get_user_model()


class StatisticsService:
    """
    Расчет статистики.

    Объекты с периодами должны получаться **ПО НАЧАЛЬНОЙ ДАТЕ**
    """

    @staticmethod
    def _current_year(_: Any) -> tuple[str, tuple[datetime, datetime]]:
        return "Текущий Год", (
            datetime(timezone.now().year, 1, 1),
            datetime(timezone.now().year, 12, 31),
        )

    @staticmethod
    def _quartile(quartile: int = 1) -> tuple[str, tuple[datetime, datetime]]:
        if quartile not in range(1, 5):
            raise ValueError("Квартиль должен быть от 1 до 4")
        return (  # type:ignore
            f"Квартиль {quartile}",
            (
                datetime(
                    timezone.now().year, 1 + 3 * (quartile - 1), 1
                ),  # pyright: ignore[reportOperatorIssue,reportOptionalOperand]
                datetime(timezone.now().year, 1 + 3 * (quartile), 1)
                - timedelta(
                    days=1
                ),  # pyright: ignore[reportOperatorIssue,reportOptionalOperand]
            ),
        )

    TYPE_STR: dict[str, Callable[[int], tuple[str, tuple[datetime, datetime]]]] = {
        "current_year": _current_year,
        "quartile": _quartile,
    }

    MODELS: list[Model | dict[Model, dict[str, Model | list[Model]]]] = [
        {
            Publication: {
                "article": Article,
                "monograph": Monograph,
                "collection": Collection,
                "field_research_report": FieldResearchReport,
            }
        },
        {
            ConferencePresentation: {
                "conference": Conference,
                "oral": [
                    MediaPresentation,
                    EducationalScientificPresentation,
                    ScientificPresentation,
                    PopScientificPresentation,
                ],
            }
        },
        Expertise,
        FieldStudy,
        OrganizationalWork, {ScientificWork: None}
    ]  # type: ignore

    @classmethod
    def get_objects(cls, filters: list[Q]) -> list[QuerySet]:
        result: list[QuerySet[Model]] = []
        for model in cls.MODELS:
            if isinstance(model, dict):
                main_model = list(model.keys())[0]
                qs = main_model.objects.filter(*filters).distinct()
                for name, submod in model[main_model].items():
                    if isinstance(submod, list):
                        for sub2mod in submod:
                            result.extend(
                                sub2mod.objects.filter(
                                    publication__in=qs.filter(publication_type=name)
                                )  # type: ignore
                            )
                    else:
                        result.extend(
                            submod.objects.filter(
                                publication__in=qs.filter(publication_type=name)
                            )  # type: ignore
                        )
            else:
                qs = model.objects.filter(*filters).distinct()
                result.extend(qs)  # type: ignore
        return result

    @classmethod
    def date_filter(cls, dates: tuple[datetime, datetime]) -> Q:
        return Q(date__gte=dates[0]) & Q(date__lte=dates[1])

    @classmethod
    def user_filter(cls, user: "User") -> Q:  # type: ignore
        return Q(author__employee=user)

    @classmethod
    def department_filter(cls, department: Department) -> Q:
        return Q(author__department_at_moment=department)

    @classmethod
    def get_statistics(
        cls,
        input_dates: str | tuple[str, int] | tuple[datetime, datetime],
        user: "User" = None,  # type: ignore
        department: Department | None = None,
    ) -> list[QuerySet]:
        filters: list[Q] = []

        # region: Dates
        dates: tuple[datetime, datetime]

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
            elif all([isinstance(input_dates[idx], datetime) for idx in range(2)]):
                # `tuple[datetime, datetime]`
                dates = input_dates  # pyright: ignore[reportAssignmentType]
        # endregion

        filters.append(cls.date_filter(dates))
        # endregion

        # region: User/Department
        if user is None and department is None:
            raise ValidationError("Укажите пользователя или департамент")
        if department is None:
            filters.append(cls.user_filter(user))
        else:
            filters.append(cls.department_filter(department))
        # endregion

        result = cls.get_objects(filters)

        return result
