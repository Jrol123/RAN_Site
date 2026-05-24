"""
Статистика
"""

from datetime import date
from typing import Any, Callable, Type

from django.contrib.auth import get_user_model
from django.db.models import Model, Q
from django.forms import ValidationError

from core.abstraction.abstractModels import (
    current_year,
    dates_for_quartile,
    dates_for_year,
)
from core.models import Department
from expertise.models import Expertise
from field_study.models import FieldStudy, FieldResearchReport
from organizational_work.models import OrganizationalWork
from publications.models import (
    Publication,
)

from conferences_presentations.models import (
    ConferencePresentation,
)
from reviews.models import QualifyingWork, ScientificWork
from scientific_guidance.models import ScientificGuidance
from teaching_activities.models import TeachingActivities

User = get_user_model()


class StatisticsService:
    """
    Расчет статистики.

    Объекты с периодами должны получаться **ПО НАЧАЛЬНОЙ ДАТЕ**
    """

    # region Date methods
    @staticmethod
    def _current_year(_: Any) -> tuple[str, tuple[date, date]]:
        """
        Текущий год

        Returns:
            tuple[str, tuple[date, date]]: Текущий год
        """
        return "Текущий Год", dates_for_year()

    @staticmethod
    def _quartile(quartile: int = 1) -> tuple[str, tuple[date, date]]:
        """
        Квартиль этого года

        Args:
            quartile (int, optional): Квартиль. Defaults to 1.

        Returns:
            tuple[str, tuple[date, date]]: Квартиль этого года
        """
        return (
            f"Квартиль {quartile}",
            dates_for_quartile(current_year(), quartile),
        )

    DATES_PRESETS: dict[str, Callable[[int], tuple[str, tuple[date, date]]]] = {
        "current_year": _current_year,
        "quartile": _quartile,
    }
    # endregion Date methods

    MODELS: list[Type[Model] | dict[Type[Model], list[str]]] = [
        {Publication: list(Publication.TYPES.keys())},
        {ConferencePresentation: list(ConferencePresentation.TYPES.keys())},
        Expertise,
        FieldStudy,
        FieldResearchReport,
        OrganizationalWork,
        ScientificWork,
        {QualifyingWork: list(QualifyingWork.TYPES.keys())},
        ScientificGuidance,
        TeachingActivities,
    ]

    @classmethod
    def filter_objects(cls, filters: list[Q]) -> list[Model]:
        def _bad_model(mod_dict: dict, model_name) -> bool:
            return not (
                isinstance(mod_dict[model_name], list)
                and all(isinstance(x, str) for x in mod_dict[model_name])
            )

        result: list[Model] = []
        for model in cls.MODELS:
            if isinstance(model, dict):
                main_model = list(model.keys())[0]
                if _bad_model(model, main_model):
                    raise ValueError(
                        "Неправильно задана model в MODELS: ",
                        main_model,
                        model,
                    )

                qs = main_model.objects.filter(*filters).distinct().select_related()
                for item in qs:
                    for sub in model[main_model]:
                        if hasattr(item, sub):
                            result.append(getattr(item, sub))
                            break
            else:
                qs = model.objects.filter(*filters).distinct()
                result.extend(qs)
        return result

    # region Filters
    @classmethod
    def date_filter(cls, dates: tuple[date, date]) -> Q:
        return Q(date__gte=dates[0]) & Q(date__lte=dates[1])

    @classmethod
    def user_filter(cls, user: "User") -> Q:  # type: ignore
        return Q(author__employee=user)

    @classmethod
    def department_filter(cls, department: Department) -> Q:
        return Q(author__department_at_moment=department)

    # endregion

    @classmethod
    def get_filtered_objects(
        cls,
        input_dates: str | tuple[str, int] | tuple[date, date],
        user: "User | None" = None,  # type: ignore
        department: Department | None = None,
        is_global: bool = False
    ) -> list[Model]:
        filters: list[Q] = []

        # region Dates assign
        dates: tuple[date, date] | None = None
        # region Outer type check
        if isinstance(input_dates, str) and input_dates in cls.DATES_PRESETS.keys():
            # `str`
            dates = cls.DATES_PRESETS[input_dates](-1)[
                1
            ]  # pyright: ignore[reportArgumentType]
        elif not isinstance(input_dates, tuple):
            raise ValidationError("Неправильный формат даты")
        # endregion
        # region Inner type check
        if not dates:
            # `tuple`
            if len(input_dates) != 2:
                raise ValidationError(
                    f"Неправильный формат `tuple`. Полученные данные: {input_dates}"
                )
            if isinstance(input_dates[0], str) and isinstance(input_dates[1], int):
                # `tuple[str, int]`
                if input_dates[0] not in cls.DATES_PRESETS.keys():
                    raise ValidationError(
                        f"Неправильный тип даты. Доступные типы: {list(cls.DATES_PRESETS.keys())}"
                    )
                dates = cls.DATES_PRESETS[input_dates[0]](input_dates[1])[
                    1
                ]  # pyright: ignore[reportArgumentType]
            elif all([isinstance(input_dates[idx], date) for idx in range(2)]):
                # `tuple[date, date]`
                dates = input_dates  # type: ignore
            else:
                raise ValidationError(
                    f"Неправильные данные даты. Полученные данные: {input_dates}"
                )
        # endregion
        filters.append(cls.date_filter(dates))
        # endregion

        # region User/Department assign
        if user is None and department is None and not is_global:
            raise ValidationError("Укажите пользователя или подразделение")
        elif user is not None and department is not None:
            raise ValidationError(
                "Фильтрация не должна идти одновременно и по пользователю и по подразделению"
            )

        if user is not None:
            filters.append(cls.user_filter(user))  # pyright: ignore[reportArgumentType]
        else:
            filters.append(cls.department_filter(department))
        # endregion

        result = cls.filter_objects(filters)

        return result
